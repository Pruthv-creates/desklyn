# Interview prep

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**Learn the story, know your numbers, and practise the hard questions out loud until you can answer without notes.**

## The 2-minute story

**Say it out loud until it takes under two minutes, then fill the blanks with your measured numbers.**

I built Front Desk AI, a voice receptionist for Indian clinics. A clinic forwards its busy and after-hours calls to it; it speaks Hindi, English or Hinglish, books into the clinic's real schedule and confirms on WhatsApp.

The live call runs on LiveKit Agents: streaming speech-to-text, a small, fast model on Groq that calls tools, and streaming speech back. A turn detector and adaptive interruption handling keep the conversation natural, and p95 response time on phone lines is \[number\].

The agent never touches the database. It calls narrow API tools, and Postgres makes double-booking impossible with an exclusion constraint. Every write carries an idempotency key, so retries are safe.

After the call, a LangGraph workflow summarises it, sends the WhatsApp confirmation and waits, sometimes for days, for the patient to tap Reschedule or Cancel, resuming from a Postgres checkpoint.

I measured everything: \[number\] simulated calls graded on database state give \[number\]% task success, a minute costs ₹\[number\], and failure drills show calls survive a provider outage.

## Numbers to know

**Fill the last column as you measure; an interviewer trusts a number you measured over any adjective.**

| Metric | Target | Yours |
| --- | --- | --- |
| p50 response time, caller stops to agent speaks | 0.8 s |  |
| p95 response time | 1.2 s or less |  |
| Task success, 200 text simulations | 90%+ |  |
| Task success, 50 audio simulations | 90%+ |  |
| Rule breaks | 0 |  |
| False interruptions per call | As low as possible |  |
| STT digit accuracy on 8 kHz Hinglish clips | Measure |  |
| Phone numbers correct in simulated bookings | 99%+ |  |
| Cost per call-minute | ₹2.5 or less |  |
| Double-bookings under 50 concurrent holds | 0 |  |
| API p95 at 50 requests a second | Under 300 ms |  |
| Simultaneous calls tested | 10 |  |

## Hard questions with model answers

**Answer in your own words; these show the shape of a strong answer, not a script.**

- **Walk me through a call.** The clinic's number forwards a busy or unanswered call to our Plivo number, which sends a SIP invite to LiveKit; LiveKit creates a room and dispatches the agent. The agent loads the business by the dialled number and plays a recorded greeting. Then it loops through streaming STT, turn detection, a Groq model calling API tools, and streaming TTS. It holds a slot, reads it back and confirms with an idempotency key. After the hang-up, a LangGraph workflow sends the WhatsApp confirmation and schedules reminders. Use the diagram in Tech design.
- **How do you prevent double-booking?** An exclusion constraint on staff and time range for held and confirmed rows, so Postgres rejects the second overlapping insert atomically. Holds expire after 3 minutes, and idempotency keys make retries safe.
- **Groq goes down mid-call. What does the caller notice?** Little: LiveKit's FallbackAdapter switches to the backup model, and the caller hears at most a filler phrase. The drill video shows it.
- **Why not a speech-to-speech model?** The cascaded pipeline gives Indian voices, control and logs at each step, transcripts for evals and a lower cost. Speech-to-speech gets re-tested every quarter.
- **How would you cut latency further?** Measure first, then: preemptive generation, more pre-recorded phrases, a smaller model for easy turns, shorter prompts, and starting tool calls as early as possible.
- **How do you evaluate a voice agent?** Unit tests for tool order and rules on every pull request; text simulations graded on database state; audio simulations for latency and turn-taking; and a weekly review of real failed calls, each turned into a new scenario.
- **How do you control cost?** Meter every call; pre-record fixed phrases; keep the prompt short and the model small; cap call length, minutes per business and calls per number. Know what the ₹0.73 a minute for LiveKit Cloud hosting buys.
- **How do you stop it giving medical advice or being manipulated?** Answers come only from an owner-approved list; emergencies are routed, never triaged; tools act only on the caller's own data; the API validates everything; adversarial scenarios run in CI.
- **Why LangGraph for the after-call work?** It pauses for days waiting for a WhatsApp reply and resumes from a Postgres checkpoint after crashes or deploys, with branching built in. Nodes can run twice, so every side effect has a dedupe key.
- **How would you scale to 1,000 clinics?** Agents autoscale on LiveKit Cloud and the API is stateless, so servers aren't the limit; provider rate limits are. Answer with per-provider concurrency limits, paid tiers and backup providers, then connection pooling, a read replica for dashboards, and each clinic on its own number and WhatsApp sender.
- **What would you do differently?** Answer honestly after Dec 31, from what your evals and drills showed.
