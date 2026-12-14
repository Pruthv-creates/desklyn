# Build guide

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**Every day runs the same loop: learn the idea, plan it with Claude Code, build in small reviewed steps, write the core piece by hand, prove it with a test, then explain it back to me.** Start each day at the tracker below; each day's prompts are in the tabs under this one.

## Tracker

**One row a day, top to bottom; set each row's status as you go.** Each row's prompts, learning notes and questions are in the week tab it links to. If a day slips, the next day starts by finishing it.

| Date | Build | Done when | Guide | Status |
| --- | --- | --- | --- | --- |
| **Fri Dec 11** | Setup: business registration choice and KYC; accounts (LiveKit Cloud India, Sarvam, Groq, Plivo, Supabase Mumbai, Meta with the WhatsApp test number); tools installed; repo skeleton with pre-commit and CI | KYC submitted; CI green on the first pull request | Dec 11–13 · Voice | Not started |
| **Sat Dec 12** | Raw voice loop with no framework, timed per stage; then the same agent in LiveKit console mode with Sarvam, Groq, the turn detector and adaptive interruptions | Each stage's latency logged; the first LiveKit text-mode unit test passes | Dec 11–13 · Voice | Not started |
| **Sun Dec 13** | Speech bake-off on 30 Hinglish clips at 8 kHz; turn settings A against B; noise and false-interruption tuning; cost per minute | Bake-off report; 10 scripted audio cases pass; ₹2.5 a minute or less, or a written fix | Dec 11–13 · Voice | Not started |
| **Mon Dec 14** | Data model: migrations, the no-double-booking constraint, row-level security | Migrations run up and down; business A can't read business B's rows | Dec 14–20 · Bookings and agent | Not started |
| **Tue Dec 15** | Availability engine in IST, with durations and buffers | Property-based tests pass | Dec 14–20 · Bookings and agent | Not started |
| **Wed Dec 16** | Booking tools: hold, confirm, reschedule, cancel, expired holds | 50 parallel holds give one booking; a replayed key gives one booking | Dec 14–20 · Bookings and agent | Not started |
| **Thu Dec 17** | FastAPI: every route in the endpoint table | Tests for every route, including 401, 403 and cross-business | Dec 14–20 · Bookings and agent | Not started |
| **Fri Dec 18** | Agent tools wired to the API; prompt v1 with the read-back rule | A console call books a slot in Postgres; the tool-order test passes | Dec 14–20 · Bookings and agent | Not started |
| **Sat Dec 19** | Call rules: reschedule, cancel, FAQ, transfer, emergencies, abuse, silence, language, digits | 15+ scenarios with zero rule breaks | Dec 14–20 · Bookings and agent | Not started |
| **Sun Dec 20** (light) | Week review; first mock interview | Week note written | Dec 14–20 · Bookings and agent | Not started |
| **Mon Dec 21** | LangGraph after-call workflow with the Postgres checkpointer | Crash and resume sends no duplicate message | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Tue Dec 22** | WhatsApp: templates, webhook, Reschedule and Cancel replies | A real confirmation on your phone; Cancel frees the slot | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Wed Dec 23** | Reminders, owner digest, data retention | Each reminder fires exactly once | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Thu Dec 24** | Guardrails (limits, minute caps, masking, kill switch); Sentry and LangSmith | Limit, masking and kill-switch tests pass | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Fri Dec 25** (light) | Catch-up only | — | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Sat Dec 26** | Dashboard: login, settings, services, staff, FAQ, bookings | Playwright smoke test passes | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Sun Dec 27** | Dashboard: calls, callback tasks, usage, browser test call; second mock interview | A browser test call books a slot | Dec 21–27 · Follow-ups and dashboard | Not started |
| **Mon Dec 28** | Eval harness on LiveKit simulations, with database checks | Harness self-test passes | Dec 28–31 · Evals and launch | Not started |
| **Tue Dec 29** | 200 text and 50 audio simulations; fix the top 5; CI eval gate | 90%+ task success with zero rule breaks | Dec 28–31 · Evals and launch | Not started |
| **Wed Dec 30** | Deploy; phone line if KYC is done; load test | Production smoke call; load targets met | Dec 28–31 · Evals and launch | Not started |
| **Thu Dec 31** | Failure drills, README, v1.0; final mock interview | **Front Desk interview-ready** | Dec 28–31 · Evals and launch | Not started |

## If you fall behind

**Cut scope in this order and keep the date.** Each cut item moves to January without blocking the launch.

1. Owner's daily digest
2. Usage summary in the dashboard
3. Browser test call (use LiveKit's Agent Console instead)
4. Simulations: 200 text and 50 audio down to 100 and 20
5. Load test: run it in January, before the first paying customer

**Never cut:** the no-double-booking test, emergency handling, the read-back before confirming, the failure drills and the eval report. Those make it safe to sell, and they're what interviewers ask about.

## The daily loop

**About 7–8 focused hours in eight steps. You learn before you prompt, and you explain before you close.**

1. **Check in (5 min).** Tell me "Day N starting" in this chat. I'll flag anything that changed or that people usually get wrong.
2. **Learn first (30–45 min).** Read the day's links and write 3–5 lines in `docs/notes/dayNN.md` in your own words. If you can't explain the idea, ask me before building.
3. **Plan (15 min).** Paste the day's first prompt into Claude Code in plan mode. Read the plan, push back on anything you don't understand, then approve.
4. **Build in small steps (4–5 h).** One prompt at a time. Read every diff against the review checklist, run the tests after each step, and commit when they pass.
5. **By hand (30–60 min).** Write the day's core piece yourself, with no AI typing, then ask Claude to review it.
6. **Prove it (30 min).** Run the "Done when" check. Open a pull request whose description says what, why, the tradeoffs and the numbers, in your own words.
7. **Explain it back (20 min).** Answer the day's questions here without notes. I'll push on weak spots the way an interviewer would.
8. **Close (5 min).** Set the day's Status in the tracker and note anything for tomorrow.

Mock interviews with me, 45 minutes each: Dec 20, Dec 27 and Dec 31.

## Working with Claude Code

**Claude Code writes most of the code; you own every decision and every line. These rules keep it that way.**

- **Plan before code.** Start with `claude --permission-mode plan`, or press Shift+Tab until the status bar shows plan mode. Claude reads and proposes without editing until you approve ([common workflows](https://code.claude.com/docs/en/common-workflows)).
- **One task per session.** Run `/clear` between unrelated tasks so old context doesn't steer new work. `claude --continue` resumes the last session when a task spans days.
- **Make it prove things.** Ask "run the tests and show me the output". Never accept "this should work".
- **Never accept** weakened or deleted tests, a bare `except`, secrets in code, dependencies you didn't approve, or TODOs where error handling should be.
- **Ask why, every time.** "What alternative did you reject?" "What breaks if Redis is down?" "What does this add to latency or cost?"
- **Ask for a strict review.** "Review this diff as a senior engineer: list bugs, missing tests and risks." Then fix what it finds.
- **Use subagents for digging.** "Use a subagent to find how LiveKit's FallbackAdapter decides to switch" keeps the main session's context clean.
- **Stuck for 30 minutes?** Paste the error, the diff and what you tried here.
- **Keep CLAUDE.md current.** When we settle a convention, add one line, and keep the file under 200 lines ([memory docs](https://code.claude.com/docs/en/memory)).

## CLAUDE.md

**Claude Code reads `CLAUDE.md` from the repo root at the start of every session, so teaching mode and the project's rules live there.** It guides Claude but doesn't enforce anything; tests, CI and hooks do. Paste it on Day 1 and fix the commands once the repo exists.

```markdown
# Front Desk AI

AI voice receptionist for Indian clinics and salons. It answers forwarded calls in Hindi, English and Hinglish, books appointments without double-booking, confirms on WhatsApp and shows the owner every call.
Read docs/PRD.md (what we build) and docs/ARCHITECTURE.md (how) before any change that spans more than one file.

## Teaching mode
I'm the developer, and I must be able to explain every line in an interview.
- Start each task with a short plan: files you'll touch, the approach, and one alternative you rejected and why. Wait for my go-ahead.
- Work in small steps (under ~150 changed lines). After each step, stop and explain what changed, why, the edge cases, the failure modes, and any latency or cost impact.
- Tests first for logic. Show me the test output; never say "should work".
- Never delete, skip or weaken a failing test without asking me.
- End each task with two questions that check I understood it.

## Layout
- shared/  Pydantic models, availability engine, PII masking (pure, no I/O)
- agent/   LiveKit Agents voice agent: prompts, tools, call rules
- api/     FastAPI app, services, Alembic migrations
- worker/  Celery tasks and the LangGraph after-call graph
- evals/   scenarios, speech bake-off, simulation runs, reports
- web/     Next.js dashboard (TypeScript)
- infra/   docker-compose, Caddy, k6, deploy scripts

## Commands (correct these on Day 1)
- uv sync: install Python dependencies
- uv run pytest -q: all Python tests
- uv run ruff check . && uv run ruff format .: lint and format
- uv run mypy shared api worker: type checks
- docker compose -f infra/docker-compose.yml up -d: local Postgres and Redis
- uv run alembic upgrade head: migrations

## Rules
- Store timestamps as timestamptz in UTC; compute in the business's timezone (Asia/Kolkata). No naive datetimes.
- Money in paise (int). Durations in minutes (int). Booking ranges are half-open [start, end) and include the buffer.
- Postgres enforces booking rules (exclusion constraint). Never check-then-insert in code.
- Every network call has a timeout. Retry only idempotent calls. Agent writes carry an Idempotency-Key.
- Never log phone numbers, names or transcripts in plain text; use shared.pii.mask().
- Secrets come only from environment variables; .env is never committed.
- Ask before adding a dependency, and say why.
- Commit messages use conventional prefixes: feat:, fix:, test:, docs:, chore:.
```

## Review checklist and git flow

**Read every diff against this list before you accept it.**

- **Does what the PRD says,** including the edge cases the day's prompt names.
- **Tests:** new logic has tests that failed before the change; no test was weakened; concurrency tests pass 20 runs in a row.
- **Errors:** every network call has a timeout; retries only on idempotent calls; errors are typed, logged once and never swallowed.
- **Data:** writes run in transactions; agent writes carry idempotency keys; timestamps are timezone-aware; money is in paise.
- **Security:** every route is authenticated and scoped to one business; inputs are validated with Pydantic; no PII or secrets in logs.
- **Performance:** no query per row; indexes for new queries; nothing slow on the call path.
- **Readability:** names say what things are; functions do one thing; comments explain why, not what.

**Git flow**

- `main` is protected. One branch per day, like `day-04-data-model`.
- Small commits with conventional prefixes. One pull request per day with what, why, tradeoffs and numbers. CI must pass before you squash-merge.
- Tag `v0.1`, `v0.2` and `v0.3` at the end of each week, and `v1.0.0` on Dec 31.
