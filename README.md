# Desklyn

**An AI voice receptionist for businesses that live on the phone, starting with Indian clinics.** Desklyn answers a clinic's busy, unanswered and after-hours calls in Hindi, English and Hinglish. It books real appointments without double-booking, confirms them on WhatsApp, and shows the owner every call. After clinics, the same engine becomes a drag-and-drop builder for restaurants, salons, customer support and more (see [Beyond clinics](#beyond-clinics)).

> **Status:** in active development. v1 is due on 31 Dec 2026, followed by free pilots with three clinics in January. Live progress is in [docs/STATUS.md](docs/STATUS.md).

## Why

<!-- TODO(human): 2–4 sentences in your own words. What problem did you see at clinics, and why does it matter? -->

## What it does

- **Answers the calls nobody picks up.** The clinic keeps its own number and forwards busy, missed and after-hours calls to Desklyn.
- **Speaks the way patients speak.** Hindi, English and code-mixed Hinglish, with natural turn-taking and interruptions.
- **Books real slots, safely.** The agent offers free times, holds one, reads the details back and confirms. Two callers can never get the same slot.
- **Follows up on WhatsApp.** A confirmation with Reschedule and Cancel buttons, then reminders 24 hours and 2 hours before.
- **Shows the owner everything.** A dashboard of bookings, calls and summaries, plus callback tasks for anything the agent couldn't handle.

## Architecture

![Desklyn architecture: a forwarded call goes through Plivo into LiveKit Cloud India, where the voice agent calls the Desklyn API on AWS Mumbai. The API writes bookings to Postgres, and workers send WhatsApp confirmations.](docs/images/architecture.png)

**The agent talks; the API and Postgres decide what's true.**

- **One call is one LiveKit room with one agent.** The agent never reads or changes bookings in the database. It can only call narrow API tools. If the API is down, it can save a callback message to one insert-only table.
- **The API is the only service that writes bookings.** A Postgres exclusion constraint, not a check in application code, rejects any overlapping slot.
- **Everything slow runs after the call.** Celery workers run a LangGraph workflow for the summary, the WhatsApp confirmation and reminders, so the caller never waits on them.

### How a call becomes a booking

1. The clinic's number forwards the call to a Plivo number, which hands it to LiveKit over SIP.
2. Sarvam turns the caller's speech into text, and a turn detector decides when they've finished.
3. The model (Groq) calls a tool. The API returns free slots, and the agent offers two.
4. The API holds the chosen slot for 3 minutes while the agent reads the details back.
5. On "haan", the API confirms the booking with an idempotency key, so a retry can't book twice.
6. After the hang-up, the workers send the WhatsApp confirmation and wait for a Reschedule or Cancel tap.

## Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| Voice runtime | LiveKit Agents (Python), LiveKit Cloud India | Real-time audio, SIP, turn detection and interruption handling |
| Speech | Sarvam (speech-to-text and text-to-speech) | Built for Indian languages and Hinglish |
| Model | Groq (`openai/gpt-oss-20b`) with fallbacks | Low latency on a live call |
| Telephony | Plivo India SIP trunk | Indian calls need a licensed Indian carrier |
| API | FastAPI | Async, typed, Pydantic validation |
| Database | Postgres on Supabase (Mumbai) | Exclusion constraints, row-level security per clinic |
| Jobs | Redis, Celery, LangGraph | Durable after-call workflow that survives restarts |
| Messaging | WhatsApp Cloud API | How Indian patients actually reply |
| Dashboard | Next.js on Vercel | Owner setup, bookings, calls |
| Hosting | AWS EC2 Mumbai, Docker Compose, Caddy | Data stays in India; simple to run |
| Quality | ruff, mypy, pytest, gitleaks, LiveKit simulations | Every change is checked; the agent is graded on what lands in the database |

## Repository layout

```text
desklyn/
├── shared/   Pydantic models, availability engine, PII masking (pure, no I/O)
├── db/       SQLAlchemy tables and Alembic migrations (planned)
├── agent/    LiveKit voice agent: prompts, tools, call rules
├── api/      FastAPI app, auth, booking services
├── worker/   Celery tasks, the LangGraph after-call workflow, WhatsApp client
├── evals/    Scenarios, speech bake-off, simulated calls, reports
├── web/      Frontend: the owner's Next.js dashboard
├── infra/    docker-compose, Caddy, deploy scripts
└── docs/     Build guide, status, architecture images
```

The Python packages form one [uv](https://docs.astral.sh/uv/) workspace. They share one lock file and one virtual environment, and `agent`, `api`, `worker` and `evals` depend on `shared`.

## Getting started

You need [uv](https://docs.astral.sh/uv/) and Docker. uv installs Python 3.12 for you.

```sh
git clone https://github.com/Pruthv-creates/desklyn.git
cd desklyn
uv sync                    # creates .venv with Python 3.12 and installs every package
cp .env.example .env       # then fill in the keys; each one says where to find it
```

Lint, type checks, tests and local Postgres and Redis are being added now. This section will list their commands when they land.

## CI/CD

![Desklyn CI/CD: a push to main triggers GitHub Actions for lint, types, tests, secret scanning and an eval gate. A release tag builds Docker images and deploys the API and workers to AWS EC2 Mumbai, the agent to LiveKit Cloud India and the dashboard to Vercel.](docs/images/ci-cd.png)

This is the target pipeline. Today it's being built step by step.

## Roadmap

| Dates (2026) | Milestone |
| --- | --- |
| 14–16 Dec | Voice: repo setup, a voice loop from scratch, then LiveKit; speech bake-off and cost per minute |
| 17–22 Dec | Bookings and the agent: data model, availability engine, booking tools, API, agent tools, call rules |
| 23–28 Dec | Follow-ups and the dashboard: LangGraph after-call flow, WhatsApp, reminders, guardrails, dashboard |
| 29–31 Dec | Evals and launch: simulated calls, CI eval gate, deploy, failure drills, v1.0.0 |

The full plan (product requirements, tech design and the day-by-day build) is in [docs/DESKLYN.md](docs/DESKLYN.md).

## Beyond clinics

Clinics are the first use case, not the whole product. Any business that loses customers to unanswered calls has the same problem: someone has to pick up, understand what the caller wants, act on it correctly, and follow up. After v1, Desklyn becomes a platform where a business **builds its own phone agent with a drag-and-drop flow builder**, with no code. Each flow is made from the same blocks: greet, ask, check availability, book, take an order, answer from FAQs, transfer to a human, and send a WhatsApp message.

| Business | What the agent handles |
| --- | --- |
| Restaurants and cloud kitchens | Table reservations, phone orders read back item by item, order-status calls |
| Salons, spas and barbers | Appointments with a chosen stylist, service durations, no-show reminders |
| Customer support | Order status, returns and refunds, routing to the right team, after-hours cover |
| Dental, physio and vet clinics | Same as v1, with their own services, staff and rules |
| Diagnostic labs | Home sample-collection slots, test prices, report-ready alerts |
| Real estate | Qualifying property enquiries and booking site visits |
| Coaching institutes and schools | Admission enquiries, demo-class bookings, fee reminders |
| Auto service centres | Service bookings, pickup slots, "your car is ready" calls |
| Home services (AC repair, plumbing, pest control) | Job bookings matched to technician slots |
| Hotels and homestays | Room availability, bookings, check-in details |
| Gyms and fitness studios | Trial classes and membership renewals |
| Online stores | Confirming cash-on-delivery orders before dispatch, delivery updates |

What carries over unchanged: the Hinglish voice runtime, the booking engine that can't double-book, the WhatsApp follow-up workflow, the owner dashboard, and the evals that grade every agent on what actually happened in the database.

This is the direction after v1, not a commitment to dates. v1 stays focused on clinics until the pilots prove it works.

## Privacy

Desklyn handles patient names and phone numbers, and is designed around that. Phone numbers are stored encrypted, with a keyed hash for lookups. Names and numbers are masked in logs and traces, and data stays in India. Until the pilots, development uses only made-up patient data.

## License

Copyright © 2026 Pruthviraj Kachate. All rights reserved.

This repository is public so its code can be read. It is not open source: no part of it may be used, copied, modified or distributed without written permission. See [LICENSE](LICENSE).
