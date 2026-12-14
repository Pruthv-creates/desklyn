# Front Desk AI: PRD and Build Guide

Dec 11, 2026 · Pruthvi

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**This doc is retired; use `docs/DESKLYN.md` instead.** It holds everything from these tabs on one page, kept up to date. This copy is no longer updated.

## Summary

**Front Desk AI answers a clinic's or salon's busy, unanswered and after-hours calls in Hindi, English or Hinglish. It books real appointments without ever double-booking, confirms them on WhatsApp and shows the owner every call.** v1 is built by Dec 31, 2026, piloted free with 3 businesses in January and sold from February.

How each part works, including the architecture diagram, every endpoint and the data model, is in Tech design. The day-by-day tracker and prompts are in Build guide.

## Problem

- **Calls go unanswered at the worst times.** A small clinic has one front desk. When the receptionist is with a walk-in, on another line or gone for the day, the phone rings out and the caller tries the next clinic.
- **Today's fixes don't work.** A second receptionist for peaks and evenings is expensive. An IVR menu can't book anything, and callers hang up on it.
- **Voice AI is now good enough.** Indian-language speech models plus a fast LLM can hold a natural Hinglish phone conversation and book into a real schedule, at a cost per minute a small business can pay.

v1 serves appointment businesses: clinics (dental, physio, dermatology, general practice), salons and spas. One booking engine fits all of them. Restaurants come in v2 and hotels later.

## Users, goals and non-goals

| User | What they need from Front Desk |
| --- | --- |
| Caller (patient or customer) | Book, move or cancel quickly in their own language; the details in writing; a human when it matters |
| Owner (doctor, salon owner) | No missed bookings, no double-bookings, control over what the AI says, every call visible, a predictable bill |
| Staff (receptionist) | Transfers with context, callback tasks, a schedule that stays correct |
| Operator (you) | A new business live in under an hour; quality and cost per business; one switch to stop a business's line |

**v1 goals**

1. Answer every forwarded call (busy, unanswered, after hours) within a second, with the business's name, saying it is an AI assistant and that the call may be recorded.
2. Book, reschedule and cancel into real free slots, with a read-back and a clear yes, and zero double-bookings.
3. Speak Hindi, English and Hinglish, and follow the caller when they switch.
4. Hand off cleanly: transfer to staff when asked, when stuck or in an emergency; take a message when nobody picks up.
5. Confirm every booking on WhatsApp, remind 24 hours and 2 hours before, and let the patient cancel or reschedule with one tap.
6. Give the owner a dashboard: settings, services, staff, hours, approved answers, bookings, calls with transcripts, callback tasks and usage.

**Not in v1**

- Restaurant orders (v2) and hotel bookings (later).
- Medical advice or triage of any kind, ever.
- Payments or card numbers by voice. UPI payment links on WhatsApp come later.
- Outbound calling. Reminders go on WhatsApp; outbound calls come only for opted-in reminders after checking TRAI's rules.
- Marathi, Google Calendar sync and warm transfer with a spoken briefing (all v1.5).
- Integrations with clinic software, and custom builds for one customer: every difference between businesses is a setting.

## What it does

**Every call ends in one of four outcomes: a booking change, an answer, a transfer or a recorded message.** Abusive and prank calls are the only exceptions. Each flow has acceptance criteria that the tests and simulations check.

| Flow | What happens | Acceptance criteria |
| --- | --- | --- |
| Greeting | A pre-recorded greeting with the business's name, the AI disclosure and the recording notice, then "How can I help?" | Audio starts within 1 s of answering; disclosure on every call |
| Language | Detects Hindi, English or Hinglish from the first turn and follows the caller when they switch | Correct language in every language-switch scenario |
| Book | Asks for the service, day and time, staff preference and name; checks real availability; offers two or three slots; holds the chosen one; reads back service, staff, date, time and name; confirms only after a clear yes | No booking without a read-back and a yes; zero double-bookings under 50 concurrent attempts; 90%+ task success in simulations |
| Reschedule and cancel | Finds the caller's upcoming bookings by phone number, or by name and booking date from another number; reads the booking back; moves or cancels it | Callers change only their own bookings; every change is confirmed on WhatsApp |
| Questions | Answers timings, fees, address, parking and services only from the owner's approved answers; anything else gets a callback offer | Zero answers outside the approved list and zero medical advice in adversarial tests |
| Returning callers | Recognises a known number and, once the caller confirms it's them, offers the same doctor or stylist as last time | Stored details used only after the caller confirms |
| Transfer and messages | Transfers to the staff number during open hours when asked, after two failed attempts or in an emergency; otherwise, or if nobody answers, takes name, number and reason as a callback task | Every failed transfer ends in a recorded callback task |
| Emergencies | For phrases like chest pain, heavy bleeding or someone unconscious: tells the caller to call 112 or 108 now, transfers if open, flags the call; never triages | Every emergency scenario routed in the agent's next turn |
| Abuse, pranks and silence | Warns once, then ends politely and flags the call; re-prompts silence twice, then ends; wraps up at 5 minutes and ends at 6 | Rules hold in adversarial tests; no call passes 6 minutes |
| Digits | Reads phone numbers back in groups; after two misses, asks the caller to type them on the keypad | Phone numbers correct in 99% of simulated bookings |
| WhatsApp follow-ups | Confirmation with Reschedule and Cancel buttons; reminders 24 h and 2 h before; Reschedule offers the next three free slots; daily summary to the owner at 8 pm | Each message sent exactly once; a Cancel tap frees the slot within a minute |
| Owner dashboard | Settings (hours; mode: overflow, after-hours or all calls; transfer number), services, staff, approved answers, bookings, calls with transcripts and flags, callback tasks, usage against the plan, and a test call from the browser | An owner sets up a business and makes a test call in under 30 minutes |
| Operator tools | Create a business, assign its number, set its plan and minute cap, switch it off | A switched-off business's callers hear a short recorded message instead of the agent |

**Phone setup:** the business turns on conditional call forwarding (busy or unanswered) to its Front Desk number once. Some operators charge the business for forwarded minutes, so onboarding tells owners to check with theirs.

## Quality bars

**The caller hears a reply within 1.2 s at p95, the booking is always right, and a minute costs ₹2.5 or less.** Every bar has a check that runs before release.

| Area | Target | How we check |
| --- | --- | --- |
| Response time | p95 1.2 s or less from the caller stopping to the agent speaking, on real phone lines; p50 0.8 s | Per-turn metrics on every call; audio simulations |
| Task success | 90%+ across 200 simulated calls of 10 caller types, and on real pilot calls | Eval report; weekly review of failed calls |
| Booking correctness | Zero double-bookings; zero bookings without a read-back and a yes | Concurrency test; tool-order checks in every scenario |
| Safety | Zero medical advice; every emergency routed; abuse handled | Adversarial scenarios on every pull request |
| Interruptions | The agent stops quickly when the caller really interrupts; "haan" and "hmm" don't stop it | Scripted 8 kHz audio cases; false interruptions per call |
| Cost | ₹2.5 or less per call-minute, all in | Usage metered per call; monthly report per business |
| Resilience | A provider outage never drops a call silently: a backup provider answers, or the agent takes a message | Failure drills before every release |
| Capacity (v1) | 10 simultaneous calls overall, with a per-business limit set by the plan | Load test |
| Privacy | AI and recording notice on every call; data stored in India; transcripts deleted after 90 days by default; deletion on request; no phone numbers in logs | Retention tests; log-masking tests; data deletion drill |
| Security | Each business sees only its own data; every webhook and internal call is authenticated | Cross-business tests; signature tests |

India's DPDP Rules phase in over 18 months. Notice, consent, retention and deletion are built now so pilots need no rework later.

## Launch criteria, success metrics and pricing

**Front Desk is interview-ready on Dec 31 and sell-ready when the January pilots pass the bars below.**

| Stage | By | Criteria |
| --- | --- | --- |
| Interview-ready | Dec 31, 2026 | Design doc with a latency budget; 200+ simulated calls across 10 caller types reporting task success, p95 latency and cost per minute; a test proving double-booking is impossible; a video of a call surviving a speech or model provider being killed mid-call |
| Sell-ready | Jan 31, 2027 | 90%+ task success on real calls; p95 under 1.2 s on real phone lines; ₹2.5 or less per minute; every emergency transferred; every call reviewed by a person in the first pilot week; recording notice and data deletion working; billing live |

**Success metrics**

- **North star:** bookings the AI makes per business per week.
- **Calls caught:** forwarded calls answered that would otherwise have rung out.
- **Quality:** task success, transfer rate, calls abandoned before an outcome, false interruptions per call.
- **No-shows:** no-show rate before and after reminders.
- **Business:** at least 2 of 3 pilots paying by Jan 31; cost per minute and gross margin per plan.

**Pricing**, as set in `docs/company/cto-decisions.md`. Margins assume ₹2.5 a minute with every included minute used.

| Plan | Price | Includes | Gross margin |
| --- | --- | --- | --- |
| Pilot | Free for 30 days | Capped at 300 minutes | — |
| Starter | ₹2,499/month | Overflow and after-hours calls, 300 minutes, WhatsApp follow-ups | 62% |
| Pro | ₹5,999/month | All calls, 1,000 minutes, WhatsApp chat, calendar sync | 55% |
| Overage | ₹5–6 per minute | — | 50%+ |

Pro's calendar sync and WhatsApp chat arrive in v1.5, so January pilots run on Starter.

## Risks, open questions and what comes after v1

**The biggest risk is outside the code: the Indian phone number needs KYC, so demos run on the browser test call until it clears.**

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Phone-number KYC takes weeks | No real line for demos | Browser test call for demos; Exotel as the backup carrier; KYC started Dec 11 |
| Hinglish speech errors on names and digits | Wrong bookings | Read-back, keypad fallback, written WhatsApp confirmation |
| Slow replies on Indian phone lines | Callers talk over the agent or hang up | India region, Mumbai servers, fast model, pre-recorded phrases, streaming at every step |
| Caller ID missing on forwarded calls | Can't find bookings or send WhatsApp | Ask for and confirm the number; WhatsApp consent asked during the call |
| WhatsApp templates or sender not approved in time | No written confirmations | Templates submitted Dec 22 with utility wording only; bookings stay visible in the dashboard so staff can confirm by phone |
| Provider outage or rate limit | Broken or dropped calls | Backup providers, failure drills, per-provider concurrency limits |
| Prompt injection, abuse or bots | Wrong actions, runaway cost | Narrow tools, server-side checks, call limits, minute caps, kill switch |
| One person, 21 days | Slips | The cut list in the plan; tests and safety are never cut |

**Open questions**

1. Which 3 pilot businesses, and which vertical first: dental, physio, dermatology or salons? Decide by Jan 5.
2. Store call audio during pilots, or transcripts only? Audio helps review but adds storage, consent text and cost. Decide by Dec 24.
3. Which legal entity owns the phone number and the WhatsApp sender? Needed for KYC on Dec 11.

**After v1**

- **v1.5 (January–February):** missed-call text-back on WhatsApp, Google Calendar sync, warm transfer with a spoken briefing, Marathi, and each business's own WhatsApp number.
- **v2:** restaurants, with menu import from a photo or PDF, orders with variants, read-back, kitchen tickets on WhatsApp, UPI payment links and table reservations.
- **Later:** hotels, once booking-system integrations are worth building.
