# Front Desk: Architecture and Build Plan

Dec 8, 2026 · Pruthvi

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`.

**This doc is retired; use `docs/DESKLYN.md` instead.** Its tracker, architecture, endpoints, data model, test suites and cut list live there now and are kept up to date. This copy is no longer updated.

**Front Desk v1 is built, tested and deployed by Dec 31, 2026: a caller rings the clinic, the AI books a real slot without ever double-booking, the patient gets a WhatsApp confirmation, and the owner sees everything in the dashboard.** This needs about 7–8 focused hours a day, with Dec 20 and Dec 25 lighter. If you fall behind, cut from the list at the end, not from sleep or tests. One thing is outside your control: the Indian phone number needs KYC. If it is not live by Dec 30, demo with a browser call and switch the real line on in January.

## Architecture

*(Diagram in the original doc, not included in this copy: Front Desk architecture · call path, API, data and workers.)*

A forwarded call enters LiveKit over SIP; the agent talks to the caller and books only through the API's `/internal/*` tools. After the call, workers send the WhatsApp confirmation and reminders, and patients' replies come back through the WhatsApp webhook. The dashboard's test call gets a token from /v1/test-call/token and joins LiveKit from the browser, with no phone line.

## Endpoints

**Four kinds of caller reach the API, and each gets its own auth:** platforms send signed webhooks, the voice agent uses a service token, owners use their login, and you use an admin key. Every route is scoped to one business; cross-business access is blocked in the database, not just in code.

| Method | Path | Called by | Auth | Purpose |
| --- | --- | --- | --- | --- |
| POST | `/webhooks/livekit` | LiveKit Cloud | LiveKit webhook signature | Room started or finished, caller joined or left: opens and closes the call record |
| GET | `/webhooks/whatsapp` | Meta | Verify token | One-time webhook verification handshake |
| POST | `/webhooks/whatsapp` | Meta | `X-Hub-Signature-256` | Patient replies (Reschedule, Cancel) and delivery statuses |
| GET | `/internal/context?to_number=` | Agent, at call start | Service token | Business, hours, services, staff, owner-approved FAQ, transfer number, mode |
| POST | `/internal/availability` | Agent tool | Service token | Free slots for a service, staff member and date range |
| POST | `/internal/bookings/hold` | Agent tool | Service token | Holds a slot for 3 minutes while the agent reads it back |
| POST | `/internal/bookings/{id}/confirm` | Agent tool | Service token + idempotency key | Turns the hold into a booking after the caller says yes |
| POST | `/internal/bookings/{id}/reschedule` | Agent tool | Service token + idempotency key | Moves a booking to a new held slot |
| POST | `/internal/bookings/{id}/cancel` | Agent tool | Service token + idempotency key | Cancels a booking |
| GET | `/internal/callers/{phone}/bookings` | Agent tool | Service token | The caller's upcoming bookings, for reschedule or cancel |
| POST | `/internal/messages` | Agent tool | Service token | Takes a message or callback request when transfer fails |
| POST | `/internal/calls/{room}/events` | Agent | Service token | Transcript, outcome, flags (emergency, abuse) and usage at call end |
| GET, PATCH | `/v1/business` | Dashboard | Owner login (Supabase JWT) | Profile, hours, mode (overflow, after-hours, full), transfer number |
| GET, POST, PATCH, DELETE | `/v1/services`, `/v1/staff`, `/v1/availability-rules`, `/v1/exceptions` | Dashboard | Owner login | Setup: what is booked, with whom, when, and holidays |
| GET, PUT | `/v1/faq` | Dashboard | Owner login | The only answers the agent may give about fees, timings and services |
| GET, PATCH | `/v1/bookings`, `/v1/bookings/{id}` | Dashboard | Owner login | Booking list; mark no-show or cancel |
| GET | `/v1/calls`, `/v1/calls/{id}` | Dashboard | Owner login | Call log with transcript and outcome |
| GET, PATCH | `/v1/messages` | Dashboard | Owner login | Callback tasks and their status |
| GET | `/v1/analytics/summary` | Dashboard | Owner login | Calls caught, bookings made, minutes used, cost |
| POST | `/v1/test-call/token` | Dashboard | Owner login | LiveKit token for a test call from the browser (also your sales demo) |
| POST | `/admin/businesses` | You | Admin key | Creates and seeds a new business |
| GET | `/healthz`, `/readyz` | Uptime checks | None | Alive, and database, Redis and providers reachable |

**Call controls are LiveKit API calls, not our endpoints:** a transfer to staff uses SIP REFER, and ending a call removes the caller from the room.

## Data model

**Double-booking is impossible because Postgres refuses it, not because the code is careful.** Holds and bookings live in one table, and an exclusion constraint rejects any two active rows for the same staff member whose times overlap. A job runs every 30 seconds to cancel holds that expired.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE bookings ADD CONSTRAINT no_double_booking
  EXCLUDE USING gist (staff_id WITH =, during WITH &&)
  WHERE (status IN ('held', 'confirmed'));
```

| Table | Key columns | Rule |
| --- | --- | --- |
| businesses | name, timezone, mode, transfer\_number, plan, minute\_cap | Every other row carries `business_id`; row-level security on all tables |
| staff | name, role | Bookable people or chairs |
| services | name, duration\_min, buffer\_min, price | Duration plus buffer sets the slot length |
| availability\_rules | staff\_id, weekday, start\_time, end\_time | Weekly working hours |
| exceptions | staff\_id or business\_id, date range, reason | Holidays and leave |
| bookings | staff\_id, service\_id, caller\_id, during (time range), status, hold\_expires\_at, idempotency\_key | The constraint above; `held` becomes `confirmed` or `cancelled` |
| callers | phone\_hash, name, consent flags | Phone numbers stored hashed and masked |
| calls | livekit\_room, started\_at, ended\_at, outcome, transcript, flags, minutes, cost | One row per call |
| messages | caller\_id, text, status | Callback tasks for staff |
| reminders | booking\_id, kind, due\_at, sent\_at | Unique per booking and kind, so a reminder can never send twice |
| usage\_events | kind, quantity, cost | Billing ledger from day one |
| audit\_log | actor, action, entity, at | Append-only; records agent actions too |

## Day-by-day plan

**21 days in four blocks: the voice pipeline first, then bookings and the API, then follow-ups and the dashboard, then evals and launch.** Each day ends with a test or check that proves it is done; if it isn't green, the next day starts there.

The plan starts on Dec 11; the first three days' work is compressed into Dec 11–13. Prompts, learning notes and interview questions for every day are in `docs/DESKLYN.md`.

| Day | Build | Test or check that proves it done | Status |
| --- | --- | --- | --- |
| **Fri Dec 11** | Setup: choose how to register the business and start KYC; create LiveKit Cloud (India region), Sarvam, Groq, Plivo, Supabase (Mumbai) and Meta accounts with the WhatsApp test number; install uv, LiveKit CLI, Docker, Ollama; repo with `shared/`, `agent/`, `api/`, `worker/`, `evals/`, `web/`; pre-commit hooks and CI | KYC submitted; CI green on the first pull request | Not started |
| **Sat Dec 12** | Raw voice loop with no framework (mic, voice detection, Whisper, Groq, speech out), timed per stage; then the same agent in LiveKit console mode with Sarvam, Groq, the turn detector and adaptive interruptions | Each stage's latency logged; the first LiveKit text-mode unit test passes | Not started |
| **Sun Dec 13** | Speech bake-off on 30 Hinglish clips at 8 kHz (Sarvam, one alternative, local Whisper); turn settings A against B; noise filter and false-interruption tuning; cost per minute from session usage | Re-runnable bake-off report; 10 scripted audio cases pass; cost per minute ₹2.5 or less, or a written fix | Not started |
| **Mon Dec 14** | Data model: migrations for every table, the no-double-booking constraint, row-level security | Migrations run up and down on a throwaway Postgres; business A can't read business B's rows | Not started |
| **Tue Dec 15** | Availability engine: free slots from working hours minus bookings, holds and holidays, in IST, with durations and buffers | Property-based tests: no slot overlaps a booking or falls outside hours | Not started |
| **Wed Dec 16** | Booking tools: hold for 3 minutes, confirm with an idempotency key, reschedule, cancel, expired-hold cleanup | 50 parallel confirms on one slot give exactly one booking; the same idempotency key twice gives one booking | Not started |
| **Thu Dec 17** | FastAPI: every `/internal/*`, `/v1/*`, webhook and health route from the endpoint table | API tests for every route, including 401, 403 and cross-business attempts | Not started |
| **Fri Dec 18** | Agent tools wired to `/internal/*` with timeouts and retries; business loaded from the dialled number; prompt v1 with the read-back rule | Text-mode scenario "book tomorrow 5 pm" checks the tool order: availability, hold, read-back, confirm | Not started |
| **Sat Dec 19** | Call rules: reschedule and cancel, FAQ answers only from the approved list, transfer with take-a-message fallback, emergencies, abuse (warn, then end), silence, maximum call length, follow the caller's language | 15+ text-mode scenarios, one per rule, with zero rule breaks | Not started |
| **Sun Dec 20** (light) | Week note; refactor; catch up | Note written | Not started |
| **Mon Dec 21** | LangGraph after-call flow: summary as structured output, outcome, caller and booking updates, WhatsApp confirmation queued; Postgres checkpointer | Graph tests with a fake model; killed mid-run, it resumes with no duplicate side effects | Not started |
| **Tue Dec 22** | WhatsApp: Cloud API client, confirmation and reminder templates, webhook verification and signature check; Reschedule and Cancel replies resume the waiting graph | Signature tests, message payload snapshot tests, and a real end-to-end message to your own phone | Not started |
| **Wed Dec 23** | Reminders 24 hours and 2 hours before; owner's daily digest; data retention cleanup | Time-frozen tests: each reminder fires exactly once, even across worker restarts | Not started |
| **Thu Dec 24** | Guardrails: calls per caller number per day, concurrent calls per business, monthly minute cap, phone numbers masked in logs and traces, per-business kill switch; Sentry and LangSmith wired up | Limit, masking and kill-switch tests pass | Not started |
| **Fri Dec 25** (light) | Catch up only | — | Not started |
| **Sat Dec 26** | Dashboard: login, business settings (hours, mode, transfer number), services, staff, FAQ, bookings | Playwright: log in, add a service, see a booking | Not started |
| **Sun Dec 27** | Dashboard: call log with transcripts, callback tasks, analytics summary, test call from the browser; week note | Playwright: a browser test call connects; analytics API test | Not started |
| **Mon Dec 28** | Eval harness on LiveKit simulations: 10 caller types as text and audio scenarios, a database check on every run, and a free local caller model for iterating | Harness self-test: 5 calls with known outcomes are graded correctly | Not started |
| **Tue Dec 29** | Run 200 text and 50 audio simulations; fix the top 5 failures; CI eval gate (20 text scenarios on every pull request, the full run nightly) | Eval report: task success 90%+, p95 latency, false-interruption rate, cost per minute | Not started |
| **Wed Dec 30** | Deploy: agent on LiveKit Cloud (India), API and workers on AWS Mumbai with Docker Compose, dashboard on Vercel; Plivo number into LiveKit SIP and call forwarding from your phone if KYC is done; load test | Production smoke test; k6 at 50 booking requests a second with no errors and p95 under 300 ms; 10 simultaneous simulated calls stay stable | Not started |
| **Thu Dec 31** | Failure drills (kill speech-to-text, model and text-to-speech mid-call; stop the API so the agent takes a message); demo and drill videos; README with architecture, eval numbers and cost per minute; tag v1.0 | **Front Desk interview-ready** | Not started |

## Test suites

**Thirteen suites, each with a pass bar. The fast ones run on every pull request, the slow ones nightly, and the heavy ones before each release.**

| Suite | What it checks | Tools | Runs | Pass bar |
| --- | --- | --- | --- | --- |
| Unit | Availability engine, booking rules, PII masking, rate limiter, prompt builders | pytest, Hypothesis | Every commit | All pass |
| Database | Migrations up and down; row-level security between businesses | pytest on a throwaway Postgres in Docker | Every PR | No cross-business reads |
| Concurrency | Parallel confirms on one slot; repeated idempotency keys | pytest with asyncio | Every PR | Exactly one booking each time |
| API | Every route: happy path, bad input, 401, 403, cross-business | pytest + httpx | Every PR | All pass |
| Webhook security | LiveKit and Meta signatures; replayed or tampered events | pytest | Every PR | Every bad signature rejected |
| Agent behaviour (text) | Tool order and call rules for each scenario | [LiveKit Agents unit tests](https://docs.livekit.io/testing/overview/) in text mode | 20 scenarios per PR, 100 nightly | 90%+ task success, zero rule breaks |
| After-call workflow | LangGraph flow with a fake model; resume after a crash; no duplicate WhatsApp messages | pytest | Every PR | All pass |
| Scheduler | Reminders and digest at the right time, exactly once | pytest + freezegun | Every PR | All pass |
| Dashboard | Log in, set up a service, see bookings and calls, start a browser test call | Playwright | Every PR | All pass |
| Simulated calls (audio) | Whole calls: 10 personas, noise, 8 kHz, interruptions | Own harness; [`lk agent` debugger](https://docs.livekit.io/testing/debugger/) for single calls | Nightly and before release | 90%+ task success, p95 under 1.2 s, cost ₹2.5/min or less |
| Load | Booking API under load; 10 simultaneous calls | k6, harness | Before release | 0 errors at 50 req/s, p95 under 300 ms; calls stable |
| Failure drills | Speech-to-text, model, text-to-speech or API killed mid-call | Scripts plus manual calls | Before release, then monthly | Call continues or falls back to taking a message |
| Security | Secrets, vulnerable dependencies | gitleaks, pip-audit, npm audit | Every PR | Nothing high-severity |

## If you fall behind

**Cut scope in this order and keep the date.** Each cut item moves to January without blocking the launch.

1. Owner's daily digest
2. Analytics summary in the dashboard
3. Browser test call (use LiveKit's Agent Console instead)
4. Simulated calls: 200 down to 100
5. Load test: run it in January before the first paying customer

**Never cut:** the no-double-booking test, emergency handling, the read-back before confirming, the failure drills and the eval report. Those are what make it safe to sell and what interviewers will ask about.

## Sources

- [LiveKit: testing and evaluation overview](https://docs.livekit.io/testing/overview/)
- [LiveKit: CLI agent debugger](https://docs.livekit.io/testing/debugger/)
- [LiveKit: agent startup modes (console mode)](https://docs.livekit.io/agents/server/startup-modes/)
- [LiveKit: adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/)
- [LiveKit: enhanced noise cancellation](https://docs.livekit.io/transport/media/enhanced-noise-cancellation/)
- [LiveKit: DTMF and keypad input](https://docs.livekit.io/telephony/features/dtmf/)
- [Plivo: LiveKit SIP trunking guide](https://plivo.com/docs/sip-trunking/Livekit)
- [Sarvam + LiveKit](https://www.sarvam.ai/integrations/livekit)
- [Meta: WhatsApp Cloud API get started](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/)
