# FrontDesk AI × Agentic AI Course — 30-Day Build Roadmap

Dec 5, 2026 · Pruthvi

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This first roadmap was text-chat-first with voice in week 4; the current plan is voice-first.

## How this works

- **Days 1–14 (Dec 6 – Dec 19):** finish the rest of Krish Naik's 10-hour course (02:35:12 → end, \~8h40m of video) and build the FrontDesk feature that matches each section that same day.
- **Days 15–30 (Dec 20 – Jan 4):** no course left. Build the product around the agent: dashboard, chat widget, voice, notifications, deploy, first pilot clinic.
- **Daily budget:** \~35–50 min of video (≈1.5–2h with your 2–2.5× practice pace) + \~2h of FrontDesk build. Day splits below are by time; stop at the nearest natural break in the video, and if a topic lands on a different day than planned, just move its build task with it.
- **Rule:** notebook code stays in a `playground/` folder. Anything that works gets ported into the real app the same day, otherwise it never will.

## What we cut from the original 10-week plan

| Original | Now |
| --- | --- |
| 10 weeks, sequential phases | 30 days, agent-first: backend + agent before the dashboard |
| Week 1 only setup | Setup on Day 1 in \~1h, agent coding starts the same day |
| n8n for notifications | FastAPI background jobs + a cron job; n8n only if you actually need it later |
| Full patient management module | Patient = phone + name + appointment history. That's it for MVP |
| Big dashboard in weeks 2–3 | Thin dashboard in week 3, after the agent works |
| Voice in the middle | Voice in week 4, after text is solid and evaluated |

## Repo setup (Day 1, before LangGraph)

```
frontdesk-ai/
  apps/
    api/            # FastAPI + LangGraph (uv for deps)
      app/
        agent/      # graph.py, state.py, nodes/, prompts/
        tools/      # thin LangChain tool wrappers
        services/   # booking, availability, clinics (plain Python, no LLM)
        db/         # Supabase/Postgres client, migrations
        api/        # routes: /chat, /clinics, /appointments
      tests/        # pytest + evals/
    web/            # Next.js + TypeScript + Tailwind (dashboard + chat widget)
  playground/       # course notebooks, throwaway experiments
  docs/
```

Core tables (Supabase Postgres): `clinics`, `doctors`, `doctor_schedules` (weekday, start, end, slot\_minutes), `clinic_holidays`, `patients` (clinic\_id, phone, name), `appointments` (clinic\_id, doctor\_id, patient\_id, starts\_at, ends\_at, status), `conversations`, `messages`, `handoffs`, later `kb_chunks` for RAG.

Two decisions to lock in on Day 1:

1. **Every table has `clinic_id`**, and Supabase RLS is on from the start. Tenant isolation is much harder to add later.
2. **Double-booking is blocked by the database,** not the LLM: an exclusion constraint on `(doctor_id, tstzrange(starts_at, ends_at))` using `btree_gist`, for active appointments only. The agent can be wrong; Postgres won't be.

## Weeks 1–2: course + build in parallel

| Day | Date | Course (timestamps) | FrontDesk build |
| --- | --- | --- | --- |
| 1 | Dec 6 | LangGraph 02:35 → \~03:12 | Repo + Supabase project + schema + seed 1 clinic / 2 doctors. First graph: a router node that classifies intent (info / booking / handoff) |
| 2 | Dec 7 | LangGraph \~03:12 → \~03:50 | `services/` in plain Python: get\_clinic\_info, list\_doctors, slot generation, check\_availability (respects schedules + holidays + existing bookings). Wrap as tools, ReAct-style agent answers "Is Dr. Shah free Tuesday evening?" |
| 3 | Dec 8 | LangGraph \~03:50 → \~04:26 | book / cancel / reschedule tools with backend validation. Postgres checkpointer keyed by `thread_id` so conversations survive restarts. Patient lookup by phone |
| 4 | Dec 9 | LangGraph \~04:26 → 05:02 | Human-in-the-loop: interrupt before any write ("Confirm: Dr. Shah, Tue 6:30 PM?"). Handoff node writes to `handoffs`. FastAPI `/chat` endpoint with streaming. **Milestone: full text booking via curl/Postman** |
| 5 | Dec 10 | RAG 05:02 → \~05:45 | Write a realistic clinic knowledge file (policies, parking, payment modes, what to bring, cancellation rules). Chunk + embed into pgvector on Supabase |
| 6 | Dec 11 | RAG \~05:45 → \~06:28 | `search_clinic_knowledge` tool. Rule in the prompt: hours, fees, availability come from DB tools only, never from RAG |
| 7 | Dec 12 | RAG \~06:28 → 07:10 | Better retrieval (hybrid/rerank if covered), answer with source. Start a bare Next.js chat page hitting `/chat` |
| 8 | Dec 13 | Vectorless RAG 07:10 → 08:02 | Try PageIndex on a longer clinic handbook PDF. Run the same 10 questions through vector RAG, vectorless, and "just stuff the whole doc in context". Keep whichever wins; for small clinics, context-stuffing may honestly win |
| 9 | Dec 14 | Deep Agents 08:02 → 08:45 | Staff-side ops agent (stretch): "Dr. Mehta is on leave Thursday" → finds affected appointments, proposes new slots, drafts patient messages, waits for staff approval |
| 10 | Dec 15 | Guardrails 08:45 → 09:23 | Input: prompt-injection + PII checks. Output: no diagnosis/treatment advice, emergency words → tell them to call 108 / go to nearest ER + handoff. Never say "booked" unless the tool returned success. `clinic_id` always comes from the server session, never from LLM tool args |
| 11 | Dec 16 | Evals 09:23 → \~09:57 | Build an eval set: 40–60 scripted conversations (English, Hindi, Marathi, Hinglish), including tricky ones: holiday dates, double booking, "what medicine should I take", injection attempts |
| 12 | Dec 17 | Evals \~09:57 → 10:30 | Metrics: booking correctness (check DB state, not the reply text), right tool called, refusal accuracy, handoff accuracy. Wire it as `pytest tests/evals` so you can rerun after every prompt change |
| 13 | Dec 18 | LLM Gateways 10:30 → 11:13 | Put model calls behind a gateway: Gemini primary, fallback model, per-clinic token/cost logging, timeouts and retries |
| 14 | Dec 19 | Buffer | Catch up, refactor `agent/`, write the README + an architecture diagram. **Milestone: course done, agent passes most evals** |

## Week 3: product around the agent (Dec 20 – Dec 26)

| Days | Build |
| --- | --- |
| 15–16 | Supabase Auth in Next.js. Clinic onboarding: clinic profile, hours, holidays. Doctors + schedules + fees CRUD |
| 17–18 | Dashboard: today's appointments, simple calendar/day view, cancel/reschedule from UI (reuse the same `services/`) |
| 19–20 | Handoff inbox + conversation viewer: staff see flagged chats, read the transcript, reply or mark resolved |
| 21 | Embeddable patient chat widget: one `<script>` / iframe per clinic, session persistence, typing/streaming, handoff state shown to patient |

## Week 4: voice, notifications, pilot (Dec 27 – Jan 4)

| Days | Build |
| --- | --- |
| 22–24 | Browser voice: mic → streaming STT → same LangGraph agent → TTS. Handle barge-in (stop TTS when patient talks). Test Hindi and Marathi early; check Marathi support for whichever STT/TTS provider you pick before committing, and compare with an India-focused provider if it's weak |
| 25–26 | Notifications: booking confirmation + cancellation email, reminder job (24h before), staff alert on handoff. WhatsApp later (needs Business API approval) |
| 27 | Security pass: RLS tests with two clinics (clinic A must never see clinic B), rate limiting on `/chat`, secrets out of the repo |
| 28 | Rerun full eval set, fix regressions. Measure voice latency |
| 29 | Deploy: Next.js on Vercel, FastAPI on Render/Railway/Fly, Supabase prod project |
| 30 | 2–3 min demo video + onboard one real clinic (a family doctor near you is the easiest pilot) |

## Milestones to check off

- [ ] Day 4: books, cancels and reschedules a real DB appointment through chat
- [ ] Day 7: answers clinic FAQs from the knowledge base without inventing fees or timings
- [ ] Day 12: eval suite runs with one command and gives a score
- [ ] Day 14: course finished
- [ ] Day 21: clinic can sign up, add doctors, and see bookings made by the widget
- [ ] Day 24: voice booking works end to end in English + one Indian language
- [ ] Day 30: deployed + one pilot clinic using it

## If you fall behind

Cut in this order: Deep Agents ops agent → vectorless RAG comparison → voice (move to after pilot) → calendar view (a list is fine). Never cut: DB-level double-booking protection, guardrails, evals, tenant isolation.

## Course resources

- LangGraph: https://github.com/krishnaik06/Agentic-LanggraphCrash-course
- RAG + Evals: https://github.com/krishnaik06/RAG-Tutorials
- Guardrails + Gateways: https://github.com/krishnaik06/Langchain-V1-Crash-Course
