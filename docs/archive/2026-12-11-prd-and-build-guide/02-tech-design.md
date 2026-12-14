# Tech design

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**One call is one LiveKit room with one agent. The agent only talks and calls narrow API tools; the API and Postgres decide what is true; everything slow runs after the call in workers.** This tab is the single reference for how Front Desk works: the architecture, every endpoint, the data model, how each part behaves, and the tests that prove it.

## Architecture

*(Diagram in the original doc, not included in this copy: Front Desk architecture · call path, API, data and workers.)*

A forwarded call enters LiveKit over SIP; the agent talks to the caller and books only through the API's `/internal/*` tools. After the call, workers send the WhatsApp confirmation and reminders, and patients' replies come back through the WhatsApp webhook. The dashboard's test call gets a token from `/v1/test-call/token` and joins LiveKit from the browser, with no phone line.

## Call lifecycle

*(Diagram in the original doc, not included in this copy: One booking call · 5 parts, 15 messages.)*

Return arrows are left out: each API call answers before the agent speaks again. Everything below the dashed line happens after the caller hangs up, so it never adds to the caller's wait.

## Services and repo layout

**Five parts, each with one job. Only the API writes bookings.**

| Part | Runs on | Its job | Talks to |
| --- | --- | --- | --- |
| Agent (LiveKit Agents, Python) | LiveKit Cloud, India region | The live call: speech in and out, turn-taking, tools | API `/internal/*`, LiveKit |
| API (FastAPI) | One AWS EC2 instance in Mumbai, Docker Compose | Source of truth for settings and bookings; webhooks; the owner API | Postgres, Redis, workers |
| Workers (Celery) | The same instance | After-call LangGraph flow, reminders, digest, hold expiry, retention | Postgres, Redis, WhatsApp, Groq |
| Dashboard (Next.js) | Vercel | Owner setup, bookings, calls, browser test call | API `/v1/*`, Supabase Auth, LiveKit |
| Data | Supabase Postgres (Mumbai); Redis | Postgres: bookings, calls, graph checkpoints, outbox. Redis: rate limits, short-lived dedupe keys, the job queue | — |

Booking idempotency keys live in Postgres beside the booking, so they survive restarts. Redis only holds keys that can safely expire, like webhook message ids.

```text
front-desk/
├── CLAUDE.md        project brief Claude Code reads every session
├── docs/            PRD.md, ARCHITECTURE.md, adr/, notes/, runbook.md, drills.md
├── shared/          Pydantic models, availability engine, PII masking (no I/O)
├── agent/           LiveKit agent: prompts, tools, call rules
├── api/             FastAPI app, services, Alembic migrations
├── worker/          Celery tasks, LangGraph after-call graph
├── evals/           scenarios, speech bake-off, simulation runs, reports
├── web/             Next.js dashboard
└── infra/           docker-compose, Caddy, k6, deploy scripts
```

## Endpoints

**Four kinds of caller reach the API, and each gets its own auth:** platforms send signed webhooks, the agent uses a service token, owners use their login, and you use an admin key. Every route is scoped to one business, and cross-business access is blocked in the database, not just in code.

| Method | Path | Called by | Auth | Purpose |
| --- | --- | --- | --- | --- |
| POST | `/webhooks/livekit` | LiveKit Cloud | LiveKit webhook signature | Room started or finished, caller joined or left: opens and closes the call record |
| GET | `/webhooks/whatsapp` | Meta | Verify token | One-time webhook verification handshake |
| POST | `/webhooks/whatsapp` | Meta | `X-Hub-Signature-256` | Patient replies (Reschedule, Cancel) and delivery statuses |
| GET | `/internal/context?to_number=` | Agent, at call start | Service token | Business, hours, services, staff, approved answers, transfer number, mode |
| POST | `/internal/availability` | Agent tool | Service token | Free slots for a service, staff member and date range |
| POST | `/internal/bookings/hold` | Agent tool | Service token | Holds a slot for 3 minutes while the agent reads it back |
| POST | `/internal/bookings/{id}/confirm` | Agent tool | Service token + idempotency key | Turns the hold into a booking after the caller says yes |
| POST | `/internal/bookings/{id}/reschedule` | Agent tool | Service token + idempotency key | Moves a booking to a new held slot |
| POST | `/internal/bookings/{id}/cancel` | Agent tool | Service token + idempotency key | Cancels a booking |
| GET | `/internal/callers/{phone}/bookings` | Agent tool | Service token | The caller's upcoming bookings, for reschedule or cancel |
| POST | `/internal/messages` | Agent tool | Service token | A message or callback request when a transfer fails |
| POST | `/internal/calls/{room}/events` | Agent | Service token | Transcript, outcome, flags (emergency, abuse) and usage at call end |
| GET, PATCH | `/v1/business` | Dashboard | Owner login (Supabase JWT) | Profile, hours, mode (overflow, after-hours, all calls), transfer number |
| GET, POST, PATCH, DELETE | `/v1/services`, `/v1/staff`, `/v1/availability-rules`, `/v1/exceptions` | Dashboard | Owner login | Setup: what is booked, with whom, when, and holidays |
| GET, PUT | `/v1/faq` | Dashboard | Owner login | The only answers the agent may give about fees, timings and services |
| GET, PATCH | `/v1/bookings`, `/v1/bookings/{id}` | Dashboard | Owner login | Booking list; mark no-show or cancel |
| GET | `/v1/calls`, `/v1/calls/{id}` | Dashboard | Owner login | Call log with transcript and outcome |
| GET, PATCH | `/v1/messages` | Dashboard | Owner login | Callback tasks and their status |
| GET | `/v1/analytics/summary` | Dashboard | Owner login | Calls caught, bookings made, minutes used, cost |
| POST | `/v1/test-call/token` | Dashboard | Owner login | LiveKit token for a test call from the browser, also your sales demo |
| POST | `/admin/businesses` | You | Admin key | Creates and seeds a new business |
| GET | `/healthz`, `/readyz` | Uptime checks | None | Process alive; database and Redis answer within 300 ms |

Call controls are LiveKit API calls, not our endpoints: a transfer to staff uses SIP REFER (or dials staff into the room), and ending a call removes the caller from the room.

## Data model

**Double-booking is impossible because Postgres refuses it, not because the code is careful.** Holds and bookings live in one table, and an exclusion constraint rejects any two active rows for the same staff member whose times overlap. A job cancels expired holds every 30 seconds.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE bookings ADD CONSTRAINT no_double_booking
  EXCLUDE USING gist (staff_id WITH =, during WITH &&)
  WHERE (status IN ('held', 'confirmed'));
```

| Table | Key columns | Rule |
| --- | --- | --- |
| businesses | name, timezone, mode, transfer\_number, plan, minute\_cap, owner\_id | Every other row carries `business_id`; row-level security on all tables |
| staff | name, role | Bookable people or chairs |
| services | name, duration\_min, buffer\_min, price\_paise | Duration plus buffer sets the slot length |
| availability\_rules | staff\_id, weekday, start\_time, end\_time | Weekly working hours |
| exceptions | staff\_id or business\_id, date range, reason | Holidays and leave |
| bookings | staff\_id, service\_id, caller\_id, during (time range), status, hold\_expires\_at, idempotency\_key | The constraint above; held becomes confirmed or cancelled; unique (business\_id, idempotency\_key) |
| callers | phone\_hash, phone\_encrypted, name, consent flags | HMAC for lookups; the number itself stored encrypted |
| calls | livekit\_room, started\_at, ended\_at, outcome, transcript, flags, minutes, cost | One row per call |
| messages | caller\_id, text, status | Callback tasks for staff |
| outbox | payload, created\_at, drained\_at | The agent can only insert here; a worker moves rows into messages once the API is back |
| reminders | booking\_id, kind, due\_at, sent\_at | Unique per booking and kind, so a reminder can never send twice |
| usage\_events | kind, quantity, cost | Billing ledger from day one |
| audit\_log | actor, action, entity, at | Append-only; records agent actions too |

## Latency budget

**The caller should hear the agent start about 0.8 s after they stop talking (p50), and never more than 1.2 s at p95.** These are targets per stage; on Dec 13 they get replaced by measured numbers.

| Stage | Target (p50) | How we stay inside it |
| --- | --- | --- |
| Deciding the caller has finished | 250–400 ms | A turn detector reads the words, so mid-sentence pauses don't trigger a reply and finished sentences don't wait |
| Final transcript | 50–100 ms, mostly hidden inside the wait above | Streaming STT already has most words when the caller stops |
| Model's first token | 150–250 ms | Groq; short prompt; low reasoning effort; preemptive generation |
| First audio from TTS | 100–200 ms | Streaming TTS starts on the first sentence; fixed phrases are pre-recorded |
| Network and phone line | 100–150 ms | LiveKit India region; API in Mumbai |
| **Total** | **about 0.8 s** | **1.2 s at p95** |

- **Tools add dead air.** Availability and hold must answer in under 150 ms at p95: same region, indexed queries, business context cached per call. If a tool takes over 700 ms, the agent plays a short pre-recorded filler.
- **Reasoning tokens come before the answer.** Groq's gpt-oss models reason first, and that time adds to the first token, so reasoning effort stays low and is measured.
- **Preemptive generation** starts the model on the interim transcript before the turn is confirmed. If the final words differ, that reply is thrown away: lower latency for some extra tokens.
- **Two ways to find turns, decided on Dec 13 by measurement.** A: Sarvam's STT decides when speech ended, with no separate VAD, which [Sarvam recommends](https://www.sarvam.ai/integrations/livekit) for speed. B: Silero VAD, LiveKit's turn detector and [adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/), which needs a VAD. A should be faster; B should cope better with "haan", coughs and pauses.

## Inside the agent

**The agent is one LiveKit `AgentSession`: a noise filter, streaming STT, turn handling, a Groq model that calls tools, and streaming TTS, each with a backup.**

| Stage | Choice | Backup |
| --- | --- | --- |
| Noise filter | Krisp BVC Telephony (needs LiveKit Cloud) | None; only one noise filter ever runs |
| Speech-to-text | Sarvam `saaras:v4`, code-mixed Hindi and English | A second streaming provider picked in the Dec 13 bake-off, through `FallbackAdapter` |
| Turn handling | Option A or B from the latency budget | LiveKit falls back to VAD-based interruptions if the adaptive model is unavailable |
| Model | Groq `openai/gpt-oss-20b` or `openai/gpt-oss-120b`, low reasoning effort, picked by bake-off | A second provider through `FallbackAdapter` |
| Text-to-speech | Sarvam `bulbul:v4-flash` with an Indian voice; fixed phrases pre-recorded | A second provider through `FallbackAdapter` |

**Interruptions.** Adaptive interruption handling (Agents 1.5+) runs an acoustic model after the VAD hears the caller, and yields the turn only for real barge-ins, not "uh-huh". When the agent yields, it stops audio, cancels the pending reply and keeps only the words actually played in the chat history. It is free for agents deployed to LiveKit Cloud; local use counts against a monthly allowance.

**The prompt** is short and written for the ear: role and AI disclosure; business facts injected per call (services, staff, hours, approved answers); today's date and the time in IST; the booking procedure; the call rules; one question at a time; times said the way people say them; no lists or markdown.

| Tool | Calls | Rule |
| --- | --- | --- |
| `check_availability` | `POST /internal/availability` | Read-only; retried once |
| `hold_slot` | `POST /internal/bookings/hold` | Returns a hold that expires in 3 minutes |
| `confirm_booking` | `POST /internal/bookings/{id}/confirm` | Only after the read-back and a clear yes |
| `find_my_bookings` | `GET /internal/callers/{phone}/bookings` | The caller's own bookings only |
| `reschedule_booking`, `cancel_booking` | `POST /internal/bookings/{id}/…` | Read back first |
| `take_message` | `POST /internal/messages` | Falls back to the outbox when the API is down |
| `transfer_to_staff` | LiveKit SIP transfer | Only to the business's registered number |
| `end_call` | LiveKit | After goodbye, abuse, silence or the time limit |

Every tool call has a 2-second timeout. Read-only calls retry once; writes retry with the same idempotency key, so a retry can never double-book.

**Transfers.** If the trunk supports SIP REFER, it hands the call to staff and frees our lines. Otherwise the agent dials staff into the room and leaves, which keeps both call legs on our bill. Day 9 checks which one Plivo supports.

**Testing hooks.** [LiveKit unit tests](https://docs.livekit.io/testing/unit-tests/) run one turn in text with `session.run` and assert on tool calls and replies with `result.expect`; `mock_tools` fakes the API. [Simulations](https://docs.livekit.io/testing/simulations/) run whole calls over text or audio.

## Booking correctness

**Postgres, not the code, makes double-booking impossible. Holds and idempotency keys make retries and dropped calls safe.**

- **The rule lives in the database.** An exclusion constraint over `(staff_id, during)` covers held and confirmed bookings, so two overlapping inserts can never both succeed, whatever the code does.
- **Hold, then confirm.** The slot is held for 3 minutes while the agent reads it back. A job cancels expired holds every 30 seconds, and confirm rejects an expired hold.
- **Idempotency keys.** Each agent write carries a key that is unique per business. A retry after a timeout returns the first result instead of creating a second booking.
- **Ranges are half-open.** `[10:00, 10:30)` and `[10:30, 11:00)` don't overlap. `during` includes the service's buffer time.
- **Time zones.** Timestamps are stored in UTC and computed in the business's zone, Asia/Kolkata. The model gets today's date and the time in IST, turns "kal shaam 5 baje" into a date and time, and the API validates it.
- **Availability is a pure function** in `shared/`, tested with property-based tests. The model never decides what's free.
- **Reschedule is atomic.** Holding the new slot and cancelling the old one happen in one transaction; if the hold fails, the original booking stands.

## After the call

**A LangGraph workflow, checkpointed in Postgres, does everything slow: the summary, the WhatsApp confirmation, reminders, and waiting days for the patient's reply.**

1. **load\_call:** transcript, flags and booking.
2. **summarize:** structured output with the outcome, intent, booking id, whether follow-up is needed and a one-line summary.
3. **update\_records:** the call row, and the caller's name if new.
4. **route:** a booking made or changed goes to step 5; a message taken notifies staff; emergencies and abuse are flagged for the owner; anything else ends.
5. **send\_whatsapp:** the confirmation template with Reschedule and Cancel buttons, deduplicated on booking and template.
6. **schedule\_reminders:** rows for 24 hours and 2 hours before.
7. **wait\_for\_reply:** `interrupt()` pauses the thread until a button tap arrives through the webhook, which resumes it with `Command(resume=…)`. Cancel frees the slot and confirms. Reschedule sends the next three free slots, waits again, then holds, confirms and sends the new confirmation.

**Why LangGraph:** the flow waits for days, must resume exactly where it stopped after a crash or a deploy, and branches on the outcome. A checkpoint is saved after each node finishes, so a node can run twice after a crash; every side effect inside a node carries a dedupe key.

**WhatsApp rules we design around**

- A business can start a conversation only with a pre-approved template. Ours are utility templates (confirmation, reminder, cancellation) at about ₹0.145 each.
- A button tap opens a 24-hour customer-service window in which free-form and interactive messages, like the slot list, are allowed.
- Webhooks are signed with `X-Hub-Signature-256` (an HMAC of the raw body) and delivered at least once, so the handler checks the signature, dedupes on message id and answers 200 at once.
- v1 sends from one shared Front Desk number that names the clinic in every message; each business's own number comes later through Embedded Signup.

## Failure modes

**No failure ends a call in silence: a backup provider takes over, or the agent takes a message that reaches the owner later.** Each row is a failure drill on Dec 31.

| What fails | What the caller hears | How it recovers |
| --- | --- | --- |
| Speech-to-text errors or slows | At worst a short pause | `FallbackAdapter` switches to the backup STT; alert |
| Model provider errors or rate-limits | At worst a filler phrase | Backup model; per-provider concurrency limits and backoff |
| Text-to-speech fails | Pre-recorded phrases still play; a backup voice for the rest | Backup TTS; alert |
| API down or slower than 2 s | "Let me take your details and the clinic will call you back" | `take_message` writes to an insert-only outbox in Postgres; a worker moves it to callback tasks when the API recovers |
| Database down | Same as the API being down | `/readyz` fails; the outbox write retries; alert |
| Redis down | Nothing | Rate limits fail open for answering calls; jobs are recorded in Postgres and a sweeper re-queues them |
| Transfer fails or nobody answers | "Nobody's free right now, I'll take a message" | Callback task plus a WhatsApp alert to the owner |
| Caller drops mid-booking | — | The hold expires in 3 minutes; confirmed bookings still get their WhatsApp |
| WhatsApp send fails | — | Retries with backoff on 5xx and 429; after 3 failures the booking is flagged in the dashboard |
| Agent process crashes mid-call | The call drops | LiveKit restarts the worker; the call is logged as failed; alert |
| Carrier or SIP trunk down | The operator's error message | A check dials the number every 5 minutes; switch forwarding to the Exotel backup number |

The outbox is a deliberate second path: the agent can insert messages into one table with an insert-only key even when the API is down. The tradeoff is one more credential in the agent, limited to inserts into that table.

## Cost per minute and scaling

**A call-minute costs about ₹2.5 with agents hosted on LiveKit Cloud, and the model is one of the smallest lines.** Rates and assumptions come from `docs/company/cto-decisions.md`.

| Item | ₹ per call-minute | Basis |
| --- | --- | --- |
| Phone line (Plivo India SIP) | 0.40 | ₹0.40 a minute |
| Agent hosting on LiveKit Cloud | 0.88 | $0.01 a minute at ₹88 per dollar |
| Speech-to-text (Sarvam) | 0.50 | ₹30 an hour |
| Text-to-speech (Sarvam) | 0.38 | ₹15 per 10,000 characters; the agent talks 40% of the call at about 14 characters a second; 25% of phrases pre-recorded |
| Model (Groq, small) | 0.11 | 5 turns a minute, 1,500 tokens in and 50 out per turn |
| WhatsApp follow-ups | 0.17 | 3 utility messages per booking at ₹0.145; one booking per 2.5 call-minutes |
| Servers, database, monitoring | 0.10 | Estimate |
| **Total** | **about 2.54** | Plus ₹200 a month per phone number |

At [Groq's prices](https://console.groq.com/docs/models), the model line works out to about ₹0.12 for `openai/gpt-oss-20b` and ₹0.23 for `openai/gpt-oss-120b` under the same assumptions, so the bigger model costs about ₹0.12 more per minute.

**Cost levers**

- Pre-record more fixed phrases: greeting, disclosure, fillers, goodbye.
- Keep the prompt short; inject only the services and answers this business needs.
- End idle calls with the silence timeout and the 6-minute limit.
- Self-host the agents later: that saves about ₹0.73 a minute but loses Krisp and the free adaptive interruption handling, which need LiveKit Cloud.

**Scaling**

- **v1:** 10 simultaneous calls on one API instance; agents scale on LiveKit Cloud.
- **The real ceiling is provider rate limits** (Groq, Sarvam), not our servers: per-provider concurrency limits, paid tiers, and backups that also absorb overflow.
- **As volume grows:** more API instances behind a load balancer (the API is stateless), Postgres connection pooling, a read replica for the dashboard, and each business on its own WhatsApp number.

## Security, privacy and abuse controls

**Every caller's words are untrusted input: the prompt shapes behaviour, but the tools, the API and the database enforce it.**

- **Tenant isolation:** owner queries run under row-level security; the internal API scopes every query by the business resolved from the call; cross-business tests run on every pull request.
- **Authentication:** owners by Supabase JWT checked against its public keys; the agent by a service token compared in constant time; webhooks by signature; admin routes by a separate key.
- **Secrets:** environment variables and provider secret stores only; gitleaks runs in pre-commit and CI.
- **Personal data:** phone numbers stored encrypted, with an HMAC for lookups; names and numbers masked in logs, Sentry and traces; transcripts deleted after 90 days by default; deletion on request.
- **Notices and consent:** the AI and recording notice opens every call; WhatsApp consent is asked during the call.
- **LLM risks** ([OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/)): tools act only on the caller's own bookings, there is no free-form database access, and injection attempts are test scenarios. Groq hosts Llama Prompt Guard 2 in preview, a small classifier worth testing as an extra injection check.
- **Runaway cost:** calls per caller number per day, simultaneous calls per business, a monthly minute cap, a 6-minute call limit, a silence timeout, a cap on model calls per call, and kill switches per business and global.
- **Toll fraud:** the agent dials out only to the business's registered transfer number, and carrier permissions are limited to India.

## Test suites

**Thirteen suites, each with a pass bar: fast ones on every pull request, slow ones nightly, heavy ones before each release.**

| Suite | What it checks | Tools | Runs | Pass bar |
| --- | --- | --- | --- | --- |
| Unit | Availability engine, booking rules, PII masking, rate limiter, prompt builders | pytest, Hypothesis | Every commit | All pass |
| Database | Migrations up and down; row-level security between businesses | pytest on a throwaway Postgres (testcontainers) | Every PR | No cross-business reads |
| Concurrency | Parallel holds on one slot; replayed idempotency keys | pytest with asyncio | Every PR | Exactly one booking each time |
| API | Every route: success, bad input, 401, 403, cross-business | pytest + httpx | Every PR | All pass |
| Webhook security | LiveKit and Meta signatures; replayed or tampered events | pytest | Every PR | Every bad signature rejected |
| Agent behaviour | Tool order and call rules per scenario | LiveKit unit tests (text) | Every PR | Zero rule breaks |
| After-call workflow | LangGraph flow with a fake model; resume after a crash; no duplicate WhatsApp messages | pytest | Every PR | All pass |
| Scheduler | Reminders and digest at the right time, exactly once | pytest + freezegun | Every PR | All pass |
| Dashboard | Log in, set up a service, see bookings and calls, start a browser test call | Playwright | Every PR | All pass |
| Simulated calls | Whole calls by 10 caller types, checked against the database | LiveKit simulations | 20 text scenarios per PR; the full text set and audio nightly | 90%+ task success; p95 under 1.2 s; ₹2.5 a minute or less |
| Load | Booking API under load; 10 simultaneous calls | k6, simulations | Before release | Zero errors at 50 requests a second, p95 under 300 ms; calls stable |
| Failure drills | STT, model, TTS, API or Redis killed mid-call | Scripts plus manual calls | Before release, then monthly | The call continues or the agent takes a message |
| Security | Leaked secrets, vulnerable dependencies | gitleaks, pip-audit, npm audit | Every PR | Nothing high-severity |

## Key decisions and their tradeoffs

**Every choice below gives something up; knowing what it gave up is the interview answer.**

| Decision | Chosen | Over | Why | Revisit when |
| --- | --- | --- | --- | --- |
| Voice framework | LiveKit Agents | Pipecat; managed platforms like Vapi or Retell | Open source, with SIP, an India region, unit tests and simulations built in; managed platforms start faster but cost more per minute and hide the parts interviewers ask about | Not in v1 |
| Pipeline | STT → model → TTS | Speech-to-speech models | Indian voices, control and logs per step, transcripts for evals, lower cost | Every quarter |
| Turn detection | Measured Dec 13: STT endpointing, or VAD + turn detector + adaptive interruptions | Picking by intuition | Speed against robustness to "haan" and noise | After pilot calls |
| Model | A small Groq model at low reasoning effort | A large model on every turn | First-token speed and cost; a bigger model only if task success needs it | Task success under 90% |
| Booking store | Postgres with an exclusion constraint | Google Calendar as the source of truth | Correct under concurrency; calendar sync comes later as a mirror | Pro plan |
| After-call work | LangGraph on Celery | A plain Celery chain or cron jobs | Durable waits for replies, checkpoints, branching | — |
| Agent hosting | LiveKit Cloud | Self-hosting on AWS | Free adaptive interruptions, Krisp and autoscaling, for about ₹0.73 a minute more | When that ₹0.73 matters at volume |
| API hosting | One EC2 instance with Docker Compose | Kubernetes or serverless | Enough for 10 simultaneous calls and simple to run | When one server isn't enough |
| WhatsApp sender | One shared number that names each clinic | Each business's own number | Onboarding in minutes instead of a Meta approval per business | When businesses ask for their own |
| Transfer | Cold transfer, with the reason sent to the dashboard | Warm transfer with a spoken briefing | Simpler, fewer call legs | v1.5 |

## Sources

- [LiveKit: adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/)
- [LiveKit: unit tests](https://docs.livekit.io/testing/unit-tests/)
- [LiveKit: simulations](https://docs.livekit.io/testing/simulations/)
- [LiveKit: agent startup modes](https://docs.livekit.io/agents/server/startup-modes/)
- [Sarvam: LiveKit integration](https://www.sarvam.ai/integrations/livekit)
- [Groq: supported models and prices](https://console.groq.com/docs/models)
- [Plivo: LiveKit SIP trunking guide](https://plivo.com/docs/sip-trunking/Livekit)
- [Meta: WhatsApp Cloud API, get started](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/)
- [OWASP Top 10 for LLM applications](https://genai.owasp.org/llm-top-10/)
- Cost, pricing and quality-bar assumptions: `docs/company/cto-decisions.md`
