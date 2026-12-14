# Desklyn: interview answers

One entry per decision we make. Say each answer out loud in under a minute. After a build day, fill in the real numbers you measured; a measured number beats any adjective in an interview. Facts marked "as of Dec 2026" can change, so re-check them before an interview.

---

## 1. Why Postgres, and why Supabase?

**Answer (about 40 seconds)**

> "The core rule was that two callers can never get the same slot, even with concurrent requests and retries. A check-then-insert in application code races: two requests both see the slot free and both insert. So I made the database enforce it, with a Postgres exclusion constraint on staff and time range that rejects any overlapping held or confirmed booking atomically. Postgres also gave me row-level security to isolate each clinic's data, and a place for LangGraph's checkpoints. I picked Supabase because it's managed Postgres in Mumbai, next to our API, with dashboard login included and a free tier for building. I kept it portable: the dashboard only talks to our API, never to Supabase directly, so moving to RDS is mostly a connection-string change."

**Follow-ups**

- **Why not MongoDB or Firebase?** Bookings, staff and services are relational. I needed transactions and a constraint that understands time ranges (`tstzrange` with `btree_gist`).
- **Did you hit any problems?** Supabase's shared pooler in transaction mode (port 6543) doesn't support prepared statements, and asyncpg prepares statements by default, which gives "prepared statement does not exist" errors. The fix is `statement_cache_size=0`, or using session mode or a direct connection.
- **When would you leave Supabase?** When we need private networking (a VPC), read replicas, or full control over Postgres settings and extensions. Then RDS or Aurora. Before that, the first step up is Supabase Pro, because the free plan pauses a project after a week with no activity, caps each project at 500 MB and has no automatic backups (as of Dec 2026). Pro starts at $25 a month and never pauses.
- **Isn't that lock-in?** Only login is Supabase-specific. Tables, constraints, row-level security and migrations (Alembic) are plain Postgres. Changing the login provider means checking a different token issuer in the API.

**Numbers to fill in (Day 6)**

- 50 parallel holds on one slot, bookings created: ___ (must be 1)
- Booking query time at p95: ___ ms (the agent's tool budget is 150 ms)

---

## 2. Why build it instead of using a ready-made voice-agent platform?

**Answer**

> "Platforms like Plivo's AI Agents sell the voice ingredients: telephony, speech recognition, speech and a model. A clinic doesn't buy ingredients; it buys a receptionist that knows its schedule, never double-books, confirms on WhatsApp and shows the owner every call. That workflow is the product. Building on LiveKit kept control of turn-taking, tools, evals and cost. Plivo's ready-made agent was ₹3 a minute in India plus the phone line (as of Dec 2026); our estimate is about ₹2.54 a minute with everything included."

**Follow-ups**

- **What's your edge if voice keeps getting cheaper?** Cheaper voice is good for us: it's an input we can swap. New cheaper speech models go straight into our speech bake-off. The edge is booking correctness, the WhatsApp follow-up loop, local onboarding of clinics, and evals that prove the agent works.

---

## 3. How does a phone call reach the agent, and why can you swap the phone provider?

**Answer**

> "The clinic's number forwards busy, unanswered and after-hours calls to a number from a licensed Indian carrier, Plivo with Exotel as backup. The carrier sends the call over a SIP trunk to LiveKit, which opens a room and dispatches the agent. India requires calls to go through a carrier licensed in the country, which is also why the LiveKit project is pinned to the India region. LiveKit only sees a standard SIP trunk, so changing the provider is configuration, not code, the same idea as the fallback chain for the speech and model providers."

**Follow-ups**

- **Did you test with real phone calls?** v1 is tested in console mode, through browser calls and with simulations on 8 kHz audio, which is what a phone line delivers. A real number is bought only when a pilot clinic signs, because each number needs KYC and monthly rent.

---

## Template for new entries

```markdown
## N. Question

**Answer (under 60 seconds)**

> "..."

**Follow-ups**

- **Question?** Answer.

**Numbers to fill in (Day N)**

- Metric: ___
```
