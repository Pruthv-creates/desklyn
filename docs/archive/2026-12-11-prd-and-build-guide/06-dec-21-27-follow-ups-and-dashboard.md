# Dec 21–27: Follow-ups and the dashboard

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**After-call work, WhatsApp, guardrails and the owner's dashboard: everything that turns a good call into a product a clinic can run.**

## Day 11 · Mon Dec 21: LangGraph after-call workflow

**A durable workflow that summarises every call, sends the confirmation and waits for the patient's reply, surviving crashes without duplicate messages.**

**Learn first:** LangGraph [persistence and checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence), [interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) and [durable execution](https://docs.langchain.com/oss/python/langgraph/durable-execution); why side effects must be idempotent when a step can run twice.

**Build with Claude**

```text
Teaching mode. In worker/, build the after-call workflow with LangGraph 1.x. Read the persistence and interrupts docs first.
State: call_id, business_id, transcript, outcome, booking_id, summary, sent (dedupe keys), reply.
Nodes: load_call, summarize (structured output: outcome enum, intent, booking_id, follow_up_needed, one-line summary), update_records, then route:
- booking made or changed: send_whatsapp, schedule_reminders, wait_for_reply
- message taken: notify_staff
- emergency or abuse: flag_for_review
- anything else: end
send_whatsapp dedupes on "{booking_id}:{template}". wait_for_reply calls interrupt() until a button tap arrives or the appointment passes.
- Checkpointer: PostgresSaver in our Postgres; thread_id is the booking_id (or the call_id when there's no booking).
- Celery runs the graph; the WhatsApp webhook resumes the thread with Command(resume=...).
- Tests with a fake model: the happy path; a crash right after send_whatsapp, then resume, sends no second message; resuming with "cancel" cancels the booking.
Draw the graph as Mermaid in docs/. Plan first.
```

**By hand:** write the routing function and the dedupe check.

**Done when:** the crash-and-resume test passes with exactly one message sent.

**Explain it back**

- **Why LangGraph instead of a Celery chain?** The flow waits days for a reply. LangGraph checkpoints the state and resumes at the exact step; with Celery you'd build that state machine yourself.
- **A node crashes halfway. What runs again?** The whole node, from the last checkpoint, which is saved after a node completes. That's why every side effect inside a node needs a dedupe key.
- **Why structured output for the summary?** Code routes on the outcome. A schema with an enum gets validated; free text drifts.

## Day 12 · Tue Dec 22: WhatsApp messages and replies

**A real confirmation on your phone, and a tap on Cancel that frees the slot.**

**Learn first:** the [WhatsApp Cloud API getting-started guide](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/): templates, the 24-hour customer-service window, and the test number's 5-recipient limit. Webhooks arrive at least once, so handlers must be idempotent.

**Build with Claude**

```text
Teaching mode. Build the WhatsApp integration:
- A client in shared/whatsapp: send_template(...) and send_interactive_list(...), with timeouts, backoff retries only on 5xx and 429, and typed errors.
- Template definitions for submission (utility category, English and Hindi): booking_confirmed with Reschedule and Cancel quick-reply buttons, booking_reminder and booking_cancelled. Each names the clinic.
- Webhook handler: verify the GET handshake; on POST, verify the signature, dedupe by message id, map button payloads to (booking_id, action) and queue a resume of that booking's graph. Status updates (sent, delivered, read, failed) update the messages table.
- Reschedule: on a tap, send a list of the next 3 free slots; on a selection, hold and confirm, then send the new confirmation.
- Tests: valid, invalid and replayed signatures; payload snapshots; a full fake flow.
Tell me which messages are allowed only inside the 24-hour window.
```

**By hand:** submit the templates in WhatsApp Manager today, because approval can take time.

**Done when:** a real confirmation reaches your phone, and tapping Cancel cancels the booking in the database.

**Explain it back**

- **Why templates?** A business can start a conversation only with a pre-approved template. Free-form messages are allowed only inside the 24-hour window after the user messages or taps.
- **Meta sends the same webhook twice. What happens?** Message-id dedupe drops the second one. Handlers are idempotent, answer 200 at once and do the work in the background.

## Day 13 · Wed Dec 23: Reminders, digest and data retention

**Reminders that fire exactly once, a daily digest for the owner, and old data deleted on schedule.**

**Learn first:** [Celery periodic tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html) and at-least-once delivery; `SELECT … FOR UPDATE SKIP LOCKED` as a simple job queue.

**Build with Claude**

```text
Teaching mode. In worker/:
- Every minute, select due reminders (due_at <= now and sent_at is null) with FOR UPDATE SKIP LOCKED; skip cancelled or moved bookings; send; set sent_at in the same transaction that records the message id.
- Owner digest at 20:00 IST: yesterday's calls, bookings and open callback tasks.
- Nightly retention: delete transcripts older than the business's retention period (default 90 days) and keep anonymous counts.
- Expired-hold sweep every 30 seconds.
- Tests with freezegun: a reminder fires once with two workers and a restart; a cancelled booking gets none.
Explain SKIP LOCKED, and why it beats a Redis lock here.
```

**By hand:** write the due-reminders query.

**Done when:** the exactly-once tests pass.

**Explain it back**

- **How is a reminder never sent twice?** One row per booking and kind (a unique constraint), SKIP LOCKED so two workers never take the same row, sent\_at set in the same transaction, and the send keyed by the reminder's id.
- **Why poll a table instead of scheduling a delayed task per reminder?** Delayed tasks live in the broker and can be lost or duplicated on restarts. A table is the source of truth you can inspect, cancel and reschedule.
- **Why delete data at all?** Keep personal data only as long as its purpose needs: less risk, less cost, and what India's DPDP rules expect.

## Day 14 · Thu Dec 24: Guardrails and observability

**Abuse and runaway costs are capped, nothing sensitive leaks into logs, and every call can be traced.**

**Learn first:** rate-limiting algorithms (fixed window, sliding window, token bucket); denial of wallet and toll fraud, which attack your bill rather than your uptime.

**Build with Claude**

```text
Teaching mode. Add guardrails and observability:
- Redis rate limits: calls per caller number per day (default 5), simultaneous calls per business (by plan), API requests per token per minute. Pick an algorithm and justify it, and decide per limit whether it fails open or closed when Redis is down.
- Monthly minute cap per business: alert at 80%; at 100% the agent plays a short recorded message instead of answering.
- Kill switches per business and global, checked at call start.
- A cap on model calls per call and on tokens per reply.
- PII masking (phone numbers, names) in logs, Sentry events and traces.
- Outbound calls only to the business's registered transfer number.
- Sentry in api, worker and agent; LangSmith traces for model calls and the graph; per-call metrics (latency per stage, interruptions, tool errors, cost) saved on the calls row.
- Tests for each limit, the masking and the kill switches.
```

**By hand:** write the masking function and its tests.

**Done when:** the limit, masking and kill-switch tests pass, and a console call shows up in Sentry and LangSmith with no raw phone number.

**Explain it back**

- **Redis is down: fail open or closed?** Open for answering calls, because a cache outage should never drop a patient; hard caps still live in Postgres and LiveKit. Closed for admin and owner APIs.
- **How does prompt injection apply to a phone call?** The caller's words are untrusted input. Defence in depth: tools that only touch the caller's own data, server-side validation, limits and adversarial tests.

## Day 15 · Fri Dec 25 (light): Catch-up

**Two hours, no new features.** Finish anything left open, read your own code from the agent's entry point down to the database, and list five things you'd change. We'll pick one together.

## Day 16 · Sat Dec 26: Dashboard setup pages

**An owner can log in and set up their business.**

**Learn first:** the [Next.js App Router](https://nextjs.org/docs/app), including when a component must run in the browser; [Supabase Auth with Next.js](https://supabase.com/docs/guides/auth/server-side/nextjs).

**Build with Claude**

```text
Teaching mode. In web/, create a Next.js dashboard (App Router, TypeScript, Tailwind):
- Supabase Auth with email OTP; the session's JWT goes to our /v1 API on every request.
- Pages: Settings (hours; mode: overflow, after-hours or all calls; transfer number), Services, Staff, FAQ editor, and Bookings (by day; mark no-show or cancel).
- A typed API client generated from our OpenAPI schema.
- Playwright smoke test: log in as a test user, add a service, see a seeded booking.
Keep components plain, with no design system yet. Plan first.
```

**Done when:** the Playwright smoke test passes.

**Explain it back**

- **Why does the dashboard go through our API instead of straight to Supabase?** Writes need business rules (valid hours, no overlaps) that live in one place, and one path is easier to secure and test.
- **How does the API trust the dashboard's JWT?** It verifies the signature with Supabase's public keys, then checks the issuer, audience and expiry.

## Day 17 · Sun Dec 27: Dashboard calls and the browser test call

**The owner sees every call and can try the agent from the browser.** That test call is also your sales demo until the phone number is live.

**Build with Claude**

```text
Teaching mode. Add to web/:
- Calls: a list with outcome, duration and flags; a detail page with the transcript (phone masked), the summary and the linked booking.
- Callback tasks: a list, with mark-as-done.
- Usage: calls answered, bookings made, minutes used against the plan's cap, cost.
- Test call: a button gets a token from /v1/test-call/token and joins the agent from the browser with LiveKit's JavaScript SDK; the room's metadata carries the business id.
- Playwright: the test-call page connects; an API test for the usage numbers.
```

**Done when:** you book an appointment through the browser test call and see it on the Bookings and Calls pages.

**Explain it back**

- **How does a browser call reach the same agent as a phone call?** The API mints a LiveKit token for a new room with the business id in its metadata, and the agent reads the business from the metadata instead of the dialled number.
- **What's the second mock interview about?** Today, 45 minutes: the after-call workflow, WhatsApp delivery guarantees and guardrails.
