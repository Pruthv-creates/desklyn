# Desklyn status

Updated Mon 14 Dec 2026 (Day 1). `/wrap` updates this file at the end of each day. When it disagrees with `docs/DESKLYN.md`, this file wins.

## Today: Day 1, Mon 14 Dec (setup)

- [x] GitHub repo created
- [x] LiveKit Cloud project and API keys (keys kept outside the repo)
- [x] Tools installed: uv 0.13.1, lk 3.0.1, gitleaks 8.30.1, Node 24.13.0, pnpm 12.29.0, Ollama 0.40.16, Docker 29.7.2, Claude Code 2.1.239
- [ ] Check the LiveKit Cloud project is pinned to the India region
- [ ] Accounts: Sarvam, Groq, Supabase project `desklyn` in Mumbai (save the database password), Sentry, LangSmith
- [ ] Repo skeleton from the Day 1 prompt in the guide; first pull request; CI green
- [ ] `.env` created from `.env.example` (by me, not Claude) with the keys I have
- [ ] `docs/notes/day01.md` written in my own words

Next: run `/day 1` and plan the repo skeleton.

## Progress

Day 1 started on Mon 14 Dec, three days late. The guide's tracker is re-dated: the light days are gone, and Days 19 and 20 share Wed 30 Dec.

| Day | Date | Topic | Status |
| --- | --- | --- | --- |
| 1 | Mon 14 Dec | Setup and repo skeleton | In progress |
| 2 | Tue 15 Dec | Voice loop from scratch, then LiveKit | Not started |
| 3 | Wed 16 Dec | Speech bake-off, interruptions, cost per minute | Not started |
| 4 | Thu 17 Dec | Data model, migrations, row-level security | Not started |
| 5 | Fri 18 Dec | Availability engine | Not started |
| 6 | Sat 19 Dec | Booking tools and concurrency | Not started |
| 7 | Sun 20 Dec | API routes and auth | Not started |
| 8 | Mon 21 Dec | Agent tools and prompt v1 | Not started |
| 9 | Tue 22 Dec | Call rules; evening: week review and mock interview 1 (Day 10) | Not started |
| 11 | Wed 23 Dec | LangGraph after-call workflow | Not started |
| 12 | Thu 24 Dec | WhatsApp messages and replies | Not started |
| 13 | Fri 25 Dec | Reminders, digest, data retention | Not started |
| 14 | Sat 26 Dec | Guardrails and observability | Not started |
| 16 | Sun 27 Dec | Dashboard setup pages | Not started |
| 17 | Mon 28 Dec | Dashboard calls and browser test call; mock interview 2 | Not started |
| 18 | Tue 29 Dec | Eval harness | Not started |
| 19, 20 | Wed 30 Dec | Simulations and the CI gate; deploy | Not started |
| 21 | Thu 31 Dec | Failure drills, README, v1.0.0; mock interview 3 | Not started |

## Decisions newer than the guide

- **Name:** Desklyn; repo `desklyn`.
- **What it replaces:** the phone part of a receptionist's job, not the person. Starter (₹2,499 a month, 300 minutes) covers overflow and after-hours calls; taking all of a clinic's calls needs roughly ₹6–9k a month in minutes.
- **Phone line:** no Indian number and no Plivo KYC until a pilot clinic signs, because a number needs KYC and monthly rent. Until then, test with LiveKit console mode, the browser test call and 8 kHz simulations. India needs a licensed Indian carrier: Plivo, with Exotel as the alternative. LiveKit only sees a standard SIP trunk, so the carrier is configuration, not code.
- **Build, not buy:** Plivo's ready-made AI Agents cost ₹3 a minute plus the line (Dec 2026); our estimate is about ₹2.54 a minute all-in, and the clinic workflow is the product. Add Plivo's Koyal TTS (launched 18 Nov 2026; about ₹0.11 per call-minute at our character rate, against about ₹0.38 for Sarvam) to the Day 3 speech bake-off.
- **Database:** Supabase Postgres in Mumbai on the free plan while building; Pro ($25 a month) before pilots, because the free plan pauses a project after a week idle, caps it at 500 MB and has no automatic backups (Dec 2026). Local Docker Postgres for dev and tests. Through Supabase's transaction pooler (port 6543), set asyncpg `statement_cache_size=0`, or use the session pooler or a direct connection. The dashboard talks only to our API, never to Supabase.
- **Repo layout (16 Dec):** the database code gets its own package, `db/` (tables, sessions, migrations), created on Day 4, because both `api` and `worker` need it. The WhatsApp client lives in `worker/`, because `shared/` has no I/O. Workers change bookings by calling the API; the expired-hold sweep is the one exception. `web/` is the frontend, so there are no separate `frontend/` and `backend/` folders. The guide's "Services and repo layout" has the import rules and the folders inside each part.
- **Claude Code:** the VS Code extension, in Manual mode with the Learning output style; `/plan` for plans, `/day N` to start a day, `/wrap` to end it.

## Open

- Optional this week: talk to 5 clinics about missed calls, after-hours calls and how they book. If 3 of 5 feel the pain, go full speed.
