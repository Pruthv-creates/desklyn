# Desklyn

AI voice receptionist for Indian clinics. It answers a clinic's busy, unanswered and after-hours calls in Hindi, English and Hinglish, books real appointments without double-booking, confirms them on WhatsApp and shows the owner every call. v1 must be interview-ready by Thu 31 Dec 2026; free pilots with 3 clinics follow in January.

- The full plan (PRD, tech design, the 21 days, interview prep) is `docs/DESKLYN.md`. Read the part you need before any change that spans more than one file.
- Live progress and decisions newer than the guide are in docs/STATUS.md, imported below. When the two disagree, STATUS.md wins.
- Daily notes: `docs/notes/dayNN.md`.
- Background only, for context: `docs/company/` (the company plan, production standards shared by all three products, and the other two products' docs) and `docs/archive/` (earlier Desklyn plans, kept as history). Never plan from them; where they differ, the guide and STATUS.md win.

@docs/STATUS.md

## About me, and how to work with me

I'm Pruthvi, a Computer Engineering student. I'm building Desklyn to learn AI engineering hands-on, to explain every part of it in interviews, and to sell it. Pair with me; don't just do it for me.

- Start each task with a short plan: files you'll touch, the approach, and one alternative you rejected and why. Wait for my go-ahead.
- Before using a tool, library or concept that's new in this repo, explain it in two or three plain sentences.
- Work in small steps (under ~150 changed lines). After each step, stop and explain what changed and why, the edge cases, the failure modes, and any latency or cost impact.
- Leave the day's core piece (the guide's "By hand" item) to me as a TODO(human) that says what to write and what to weigh. Review my code like a senior engineer: what's wrong, what's missing, what's good.
- Tests first for logic. Show me the test output; never say "should work".
- Never delete, skip or weaken a failing test without asking me.
- Don't commit, push or merge for me. Give me the exact git commands and what each one does; I run them.
- End each task with two questions that check I understood it, and grade my answers honestly.
- If I've been stuck for 30 minutes, help me write down the error, the diff and what I tried before trying more fixes.

## Daily flow

- `/day N` starts day N: it reads the day's section of the guide, STATUS.md and my last note, teaches, then plans.
- `/wrap` ends the day: checks, quiz, notes, STATUS.md update and the git commands.
- One branch per day (like `day-01-skeleton`), one pull request per day, and CI must pass before I squash-merge.

## Layout

- shared/  Pydantic models, availability engine, PII masking (pure, no I/O)
- db/      SQLAlchemy tables, sessions, Alembic migrations (created on Day 4)
- agent/   LiveKit Agents voice agent: prompts, tools, call rules
- api/     FastAPI app, auth, booking services
- worker/  Celery tasks, the LangGraph after-call graph, WhatsApp client
- evals/   scenarios, speech bake-off, simulation runs, reports
- web/     Next.js dashboard (TypeScript)
- infra/   docker-compose, Caddy, k6, deploy scripts
- docs/    the guide, status, notes, ADRs; company/ and archive/ are background

Imports go one way: api and worker may import shared and db; agent and evals only shared. agent, api and worker never import each other. The folders inside each part are in the guide's "Services and repo layout"; create one only when its first real file arrives.

## Commands (update these once the Day 1 skeleton exists)

- `uv sync`: install Python dependencies
- `uv run pytest -q`: all Python tests
- `uv run ruff check . && uv run ruff format .`: lint and format
- `uv run mypy`: type checks (the folders are listed in pyproject.toml)
- `docker compose -f infra/docker-compose.yml up -d`: local Postgres and Redis
- `uv run alembic -c db/alembic.ini upgrade head`: migrations (from Day 4)

## Rules

- Store timestamps as timestamptz in UTC; compute in the business's timezone (Asia/Kolkata). No naive datetimes.
- Money in paise (int). Durations in minutes (int). Booking ranges are half-open [start, end) and include the buffer.
- Postgres enforces booking rules (exclusion constraint). Never check-then-insert in code.
- Every network call has a timeout. Retry only idempotent calls. Agent writes carry an Idempotency-Key.
- Never log phone numbers, names or transcripts in plain text; use shared.pii.mask().
- Secrets come only from environment variables. Never read, print or edit `.env`; I create it from `.env.example`. `.env` is never committed.
- Fake patient data only until the pilots. Never send real patient data to a free tier that may train on it.
- LiveKit, Sarvam, Groq, Supabase and Meta change their APIs often: check their current docs before writing integration code, not memory or old examples.
- Python 3.12 through uv only; never the system python3 or a global pip install.
- Ask before adding a dependency, and say why.
- Commit messages use conventional prefixes: feat:, fix:, test:, docs:, chore:.
