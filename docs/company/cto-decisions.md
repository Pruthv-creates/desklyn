# CTO Decisions: Company Tech Plan

Dec 8, 2026 · Pruthvi

> **Background for the Desklyn repo.** This is the company-level plan: three separate products, the order they're built in, pricing, quality bars, principles and the timeline to March 2027. It was exported on Dec 14 from the claude.ai doc of Dec 8, when Desklyn was still called Desklyn. Where it disagrees with `docs/DESKLYN.md` or `docs/STATUS.md`, those win.
>
> **Updated on Dec 14:** the name; the sprint dates (Day 1 is now Dec 14); the phone number, which waits for a signed pilot (KYC starts then, not on Dec 11); and the January go-live row and the business-registration question to match. There's no separate starter-template repo yet: Desklyn builds those parts in its own repo first, and they get copied out when RTO Shield starts.

**Three separate AI services for Indian businesses, each built to serve two goals: something you can sell, and a project that holds up in any AI engineering interview.** Desklyn answers calls and books appointments. RTO Shield cuts failed COD orders. The Growth Assistant grows Instagram accounts. Each has its own repo, deployment and price. They are built in a fixed order, and each must pass a quality bar before its next stage.

## At a glance

| Service | What it does | Sells to | What it proves in interviews | Order |
| --- | --- | --- | --- | --- |
| Desklyn | Answers calls (busy hours, after hours or all day), gathers details, books appointments, later takes restaurant orders, follows up on WhatsApp | Clinics and salons, then restaurants | Real-time voice: latency budgets, telephony, streaming, fallbacks across speech and model providers, simulated-call evals, cost per minute | 1st |
| RTO Shield | Confirms COD orders on WhatsApp, fixes addresses, rescues failed deliveries | Shopify D2C brands | LangGraph agents: durable workflows, waiting on real people, approvals, multi-agent, memory, time travel | 3rd |
| Growth Assistant | Analyses an Instagram account, finds rising topics, answers questions with guarded RAG, suggests and schedules posts | Small businesses and creators | NLP and RAG: embeddings, clustering, trend tests, grounded numbers, guardrails, eval design | 2nd (2-week upgrade during the pilots); SaaS later |

Together they cover classic NLP, RAG, agent workflows, real-time voice and production engineering, which spans most of what AI engineering interviews ask.

## Product decisions

1. **Separate repos, deployments and pricing.** A buyer of one service never needs the others, and an interviewer can open any one repo and see a complete system end to end.
2. **Copy the boring parts; don't share them.** One template repo holds a small production starter: a model-call wrapper with fallbacks and budgets, a rate limiter, an eval harness and a CI workflow. Each project starts from a copy, so it stands alone and you still don't build those parts three times.
3. **Build order, chosen for both goals:**
   1. **Dec 14 – Jan 31:** build Desklyn by Dec 31 and turn its pilots into paying customers by Jan 31. It is the strongest product to sell and a hard real-time systems story.
   2. **Jan 11–24:** upgrade the Growth Assistant to interview grade while the pilots run. It is already on your resume, so interviewers will dig into it.
   3. **Feb 1 – Mar 21:** build RTO Shield, your LangGraph showcase and a second product to sell, starting as the Desklyn pilots end.
   4. **After March:** launch the Growth Assistant as a paid SaaS if customers ask for it. Meta's App Review starts in December, so approval is ready by then.
4. **Two finish lines per product.** Interview-ready (design doc, evals with real numbers, failure drills, demo video) comes first. Sell-ready (pilots, support, billing, compliance) comes when someone is ready to pay. The quality bars section has both checklists.
5. **Desklyn serves appointment businesses first** (clinics, salons, spas, physios), because one booking engine fits all of them. Restaurants come second, since order-taking needs a menu engine and a kitchen hand-off. Hotels come last because they need booking-system integrations.
6. **Desklyn starts every customer in overflow mode.** The business keeps its number; calls it can't pick up, plus after-hours calls, forward to the AI. The owner takes no risk, and every caught call is visible value. Full mode comes once they trust it.
7. **Inside Desklyn, one agent covers every channel:** phone first, then WhatsApp chats and Instagram DMs to the same business, with the same knowledge, booking rules and caller memory.
8. **Each product runs its own WhatsApp follow-ups:** confirmations, reminders, owner summaries and weekly briefs.

## Desklyn v1

**V1 books appointments over the phone in Hindi, English and Hinglish, never double-books, and hands off to a human cleanly.**

**What happens on a call**

1. **Answer in under a second** with the business name; say it's an AI assistant and that the call may be recorded.
2. **Detect the language** (Hindi, English, Hinglish; Marathi in v1.5) and stay in the caller's language.
3. **Work out the intent:** book, reschedule, cancel, a question (timings, fees, location, services), talk to a person, or an emergency.
4. **Book only into real free slots:** offer two or three options, read back date, time, name and service, then confirm.
5. **Hand off cleanly:** warm transfer to staff on request or when stuck; if nobody picks up, take a message and create a callback task.
6. **Follow up on WhatsApp:** confirmation with a reschedule link, reminders 24 hours and 2 hours before, and a daily summary to the owner.

**Added because they make the product better**

- **Returning callers recognised by number** (with consent): "Same doctor as last time?"
- **Missed-call text-back:** if a caller hangs up early or the line drops, they get a WhatsApp message with a booking link.
- **No-show reduction:** reminders with one-tap reschedule, and the owner sees no-show rates per day.
- **Calls-by-hour analytics** so the owner can see when they need more staff.
- **Emergencies at clinics:** the agent says "please call 112 or 108" and transfers to staff immediately. It never gives medical advice.
- **No card numbers by voice:** payments go as a UPI link on WhatsApp.

**Voice stack**

| Layer | Decision | Why |
| --- | --- | --- |
| Framework | [LiveKit Agents](https://docs.livekit.io/agents/) (Python), media on LiveKit Cloud with the region pinned to India | Open source, you know LiveKit, and [calls involving Indian numbers fail unless the LiveKit region is India](https://plivo.com/docs/sip-trunking/Livekit) |
| Phone numbers | [Plivo India SIP trunk](https://www.plivo.com/livekit/) as primary carrier, Exotel as backup | India needs a licensed in-country carrier; Plivo is an official LiveKit partner with KYC onboarding and INR billing |
| Speech | [Sarvam](https://www.sarvam.ai/integrations/livekit) speech-to-text and text-to-speech as default, a second provider as automatic fallback through LiveKit's `FallbackAdapter` | Built for Indian languages and accents, has a LiveKit plugin; final pick by bake-off on 50 recorded Hinglish test calls |
| Pipeline | Separate speech-to-text, model and text-to-speech steps, not a speech-to-speech model | Control over each step, Indian voices, transcripts for evals, lower cost; we re-test speech-to-speech every quarter |
| Model | Small, fast model chosen by bake-off on response time, task success and cost; a bigger model only for hard turns | Response time decides whether callers trust it |
| Call logic | The live call runs as a LiveKit agent with tools: `check_availability`, `book`, `reschedule`, `cancel`, `transfer`, `take_message`. Booking rules live in code, not prompts | Predictable and testable |
| Workflows | LangGraph runs everything after and around the call: summary, confirmations, reminders, no-show follow-ups, owner approvals | Durable waits and retries. LiveKit can also [run a LangGraph graph as the call's model](https://docs.livekit.io/agents/models/llm/langchain/), so parts of the call can move into LangGraph once latency tests pass |
| Bookings | Postgres with an exclusion constraint, so two bookings can never overlap for the same doctor or stylist; Google Calendar sync for businesses that use it | Double-booking becomes impossible, not just unlikely |

**Overflow-mode setup:** the business turns on conditional call forwarding (busy or unanswered) to our number once. Some operators charge the business for forwarded minutes, so the onboarding guide must tell them to check.

**Restaurants (v2) add:** menu import from a photo or PDF (the owner approves it), orders with variants and add-ons, read-back before sending, the order ticket to the kitchen on WhatsApp or the dashboard, UPI payment links and table reservations. POS integrations come later.

## Growth Assistant: from prototype to SaaS

**Keep the analysis engine you built; rebuild the product around it.** Topic clustering, trend tests and the guarded RAG are real strengths. Streamlit, in-process FAISS and manual exports don't survive a multi-customer SaaS.

| Part | Prototype | SaaS decision |
| --- | --- | --- |
| Data in | Manual Instagram export | [Instagram API with Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login) for professional accounts, synced nightly; export upload stays as a fallback during beta |
| Frontend | Streamlit | Its own Next.js dashboard |
| Vectors | FAISS in the app process | pgvector in Postgres with a tenant filter |
| Embeddings | MiniLM (English) | Test a multilingual embedding model on Hinglish captions; switch if it clusters better |
| Numbers | The model writes numbers, then they are checked (88% numeric faithfulness) | Numbers are computed in code and handed to the model, which only phrases them; any number not in the tool results blocks the answer. Target 99%+ |
| Sentiment | RoBERTa (English) | Re-test on Hinglish and Hindi comments; replace with a multilingual model or a small model classifier if that wins |
| Evals | 12 questions | 150+ questions across 10+ real accounts, with a held-out split; every score quoted with its sample size |
| Model | Groq | Groq stays as one provider behind the LiteLLM router |

**What the product does beyond the prototype**

1. **Weekly growth brief on WhatsApp:** what worked, which topics are rising or declining, best posting times, three post ideas with hooks.
2. **Content studio:** captions, reel scripts and carousel outlines in the brand's voice and language, with one-click scheduling.
3. **Publishing with the rules built in:** Instagram's cap of 100 API posts per 24 hours, and AI-made posts marked with Meta's `is_ai_generated` flag.
4. **Comments and DMs:** suggested replies.
5. **Niche benchmarks (later, with consent):** anonymised trends across businesses in the same niche and city ("Mumbai salons"), shown only when enough businesses contribute. This gets better as we grow, which a new competitor can't copy quickly.

**Meta requirements: start in December.** Instagram requires [App Review before your app can access live data](https://developers.facebook.com/documentation/development/create-an-app/other-app-types/instagram-apis), an app serving multiple businesses needs [Advanced Access](https://developers.facebook.com/docs/instagram-platform/app-review), and you must register a deauthorise callback and a data deletion request URL. Review needs a verified business, so it is on the critical path.

**On your resume:** "100% guard accuracy" on 12 questions is easy for an interviewer to poke holes in. Once the set has 150+ questions, quote the new numbers with the count (for example, "numeric faithfulness X% on N questions").

## RTO Shield: where it fits now

**RTO Shield is the third service: your LangGraph showcase and a second product to sell.** It starts on Feb 1, as the Desklyn pilots wrap up. Its blueprint stays valid: the RTO Shield blueprint doc on claude.ai (its own project, not in this repo).

Desklyn uses many of the same LangGraph patterns first, which makes RTO Shield faster to build:

| LangGraph pattern | In RTO Shield | In Desklyn |
| --- | --- | --- |
| `interrupt()` waiting on a customer | Buyer confirms a COD order on WhatsApp | Patient picks a new slot on WhatsApp |
| Human approval | Ops approves a cancellation | Owner approves a same-day emergency slot or a discount |
| Durable timers | Follow-up if no reply in 2 hours | Reminders 24 and 2 hours before the visit |
| `Send` fan-out | Failed-delivery batch | Tomorrow's reminder batch |
| Long-term memory (Store) | Buyer delivery preferences | Returning caller's usual doctor and language |
| Time travel | "Why was this order cancelled?" | "Why was this slot given away?" |

## Architecture and stack

**The same defaults in all three repos, so your skills transfer and each repo looks familiar.** Hard-to-reverse choices (database, telephony carrier, voice framework) are decided carefully once. Easy-to-reverse ones (model, speech provider, server size) are decided by bake-offs and changed whenever the numbers say so.

| Decision | Default in every product | Exceptions | Reversible? |
| --- | --- | --- | --- |
| Shape | One FastAPI app plus background workers per product, with modules inside | Desklyn adds a separate voice-agent worker service | Hard |
| Repos | One repo per product, each started from the starter template | — | Easy |
| Database | Postgres on Supabase in the Mumbai region, one project per product; row-level security per customer; pgvector where needed | — | Hard |
| Jobs | Redis + Celery for background jobs; LangGraph's Postgres checkpoints for long-running workflows | — | Medium |
| Model calls | LiteLLM's router inside the app (fallbacks, retries, cost tracking); quotas and budgets in your own Redis and Postgres | Desklyn's live call talks to providers directly through LiveKit's fallback adapters, because every millisecond counts | Easy |
| Agent framework | LangGraph for multi-step and long-running workflows | Desklyn's live call runs on LiveKit Agents | Medium |
| Frontend | Next.js on Vercel | — | Easy |
| Hosting | AWS Mumbai, Docker Compose on small instances, managed Postgres and Redis; scale up before scaling out | — | Medium |
| Voice infrastructure | — | LiveKit Cloud, India region. Apply to [LiveKit's startup program](https://docs.livekit.io/cloud/pricing/) for a year of the Scale plan. Keep agents on LiveKit Cloud at first, because adaptive interruption handling, the turn detector and noise cancellation are included there. Self-host workers only if measured volume makes the per-minute agent fee your biggest cost | Medium |
| Phone carrier | — | Plivo India SIP primary, Exotel backup | Medium |
| WhatsApp | Meta's Cloud API directly, no reseller markup. Pilots send from your own verified number, naming the business | Later, become a Meta [Tech Provider](https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/get-started-for-tech-providers) and onboard each business's own number through Embedded Signup; businesses already on the WhatsApp Business app can keep their number | Medium |
| Payments | Razorpay subscriptions and UPI links; a usage ledger table from day one | — | Medium |
| Login | Supabase Auth (Google and phone OTP) | — | Medium |
| Monitoring | LangSmith, Sentry, uptime checks | — | Easy |
| Recordings | — | Encrypted in S3 Mumbai, deleted after 30 days unless the business asks for longer | Easy |

**Why Mumbai for everything:** Indian calls must stay in-country, Indian customers' data stays in India, and the Indian speech providers are closer. Text sent to models hosted abroad has phone numbers and names masked first.

## Unit economics

**Desklyn's cost per call-minute is about ₹1.8 with a lean stack and ₹3.8 with a heavy one, so the rule is: measure it by Dec 12, and don't sell beyond pilots until it is ₹2.5 or less.**

| Cost per call-minute (₹) | Lean | Heavy | Basis |
| --- | --- | --- | --- |
| Phone line | 0.40 | 0.40 | [Plivo India SIP rate](https://plivo.com/sip-trunking/pricing/cn), ₹0.40/min |
| LiveKit | 0.15 | 0.88 | Lean: your own agent workers. Heavy: agents hosted on LiveKit Cloud at [$0.01/min](https://livekit.com/pricing) (₹88 per $ assumed) |
| Speech-to-text | 0.50 | 0.50 | [Sarvam](https://sarvam.ai/api-pricing), ₹30 per hour |
| Text-to-speech | 0.38 | 1.01 | Sarvam, ₹15 or ₹30 per 10,000 characters; assumes the agent talks 40% of the call at about 14 characters a second, and lean pre-records 25% of phrases |
| Model | 0.11 | 0.75 | Assumes 5 turns a minute, 1,500 tokens in and 50 out per turn; small vs mid-size model |
| WhatsApp follow-ups | 0.17 | 0.17 | 3 utility messages per booking at [₹0.145 each](https://m.aisensy.com/blog/whatsapp-pricing-update-october-2026/), one booking per 2.5 call-minutes |
| Servers, database, monitoring | 0.10 | 0.10 | Estimate |
| **Total** | **1.81** | **3.81** | Plus ₹200 a month per phone number |

Running agents on LiveKit Cloud, as recommended at first, moves the lean total to about ₹2.5 per minute, right at the target. The startup program's Scale plan would cover the agent minutes during pilots.

**Desklyn pricing to test with pilots** (launch prices are your call as CEO):

| Plan | Price | Included | Gross margin at ₹2.5/min, all minutes used |
| --- | --- | --- | --- |
| Starter | ₹2,499/month | Overflow + after-hours, 300 minutes, WhatsApp follow-ups | 62% |
| Pro | ₹5,999/month | Full mode, 1,000 minutes, WhatsApp chat, calendar sync | 55% |
| Overage | ₹5–6/min | — | 50%+ |
| Pilot | Free for 30 days | Capped at 300 minutes | — |

For context, Indian voice AI platforms advertise per-minute rates starting around [₹3 a minute before telephony](https://www.plivo.com/compare/livekit-plivo), and [mid-market India-first vendors charge ₹4–7](https://caller.digital/blog/voice-ai-india-pricing-cost-breakdown). Plans with included minutes sell outcomes ("never miss a booking") rather than minutes, and most overflow customers won't use every minute.

**The other two products**

- **RTO Shield:** cost per order is mostly WhatsApp templates (₹0.145 each) plus a small model, roughly under ₹1 per order. Test ₹2–3 per COD order handled, with a ₹999 monthly minimum.
- **Growth Assistant:** test ₹999 a month per Instagram account. Keep model cost under 10% of that by generating weekly briefs through a batch API and caching niche research.

**Rule for every product:** price at least 2.5 times the fully loaded cost per unit, and show cost per unit on the dashboard from day one.

## Quality bars

**Every product has two finish lines. Interview-ready means you can defend every design choice with numbers. Sell-ready means a stranger can rely on it with their business.**

| Product | Interview-ready | Sell-ready |
| --- | --- | --- |
| Desklyn | Design doc with a latency budget per stage; 200+ simulated calls across 10+ caller types (Hindi, English, Hinglish, noisy line, elderly, interrupting, emergency, prank) with task success, p95 latency and cost per minute reported; a test proving double-booking is impossible; a video of the call surviving a speech or model provider being killed mid-call | 90%+ task success on real calls; p95 under 1.2 s from caller stopping to agent speaking on real phone lines; ₹2.5 or less per minute; every emergency transferred; every call reviewed by a person in the first pilot week; recording notice and data deletion working; billing live |
| RTO Shield | The blueprint's build plan done (MCP server, Functional API report and graceful shutdown optional); simulated-buyer evals in CI; a crash-and-resume demo with zero duplicate messages | Each brand on its own WhatsApp number via Embedded Signup; Shopify app review passed; 3 pilot brands with RTO measured before and after |
| Growth Assistant | 150+ eval questions with a held-out split; numbers computed in code with 99%+ numeric faithfulness; multilingual embedding test done; FastAPI + Next.js replacing Streamlit; demo video | Meta App Review and Advanced Access approved; per-customer data isolation; 5 owners rating weekly briefs 4/5 or better for two weeks; billing live |

**After launch, for every product:** failed conversations are reviewed weekly and turned into new test cases, and any problem a customer notices gets a written postmortem within 48 hours.

## Timeline: Dec 14, 2026 to Mar 28, 2027

**Desklyn is built by Dec 31 and has paying customers by Jan 31. The Growth upgrade runs during the pilots; RTO Shield is interview-ready by Mar 21, then one buffer week.** The sprint to Dec 31 needs about 7–8 focused hours a day and is planned day by day in `docs/DESKLYN.md`; after it, 25–30 hours a week.

Paperwork goes on the critical path once a pilot clinic signs: the phone number needs KYC and monthly rent, so we buy it only then, and demos run on the browser test call until it's live. Mark exam weeks in the table now; each one pushes everything after it back a week.

| Dates | Build | Learn in depth | Done when | Status |
| --- | --- | --- | --- | --- |
| Dec 14–16 | Desklyn sprint, voice: accounts opened on day one; a raw voice loop with no framework, then the same in LiveKit Agents console mode; speech bake-off on 50 Hinglish clips; noise filter and interruption tuning | Voice activity detection, endpointing, streaming, word error rate, turn-taking, barge-in | You can quote each stage's latency; stack picked with numbers; cost per minute measured | Not started |
| Dec 17–22 | Desklyn sprint, bookings: Postgres schema with the no-double-booking constraint; availability engine; hold, confirm, reschedule and cancel with idempotency keys; FastAPI routes; agent tools and call rules | Range types, exclusion constraints, transactions, race conditions | 50 parallel attempts at one slot give exactly one booking; every call-rule scenario passes | Not started |
| Dec 23–28 | Desklyn sprint, follow-ups: LangGraph after-call flow; WhatsApp confirmations, reminders and replies; rate limits, minute caps and PII masking; owner dashboard | LangGraph state, interrupts, checkpoints, durable timers (do your course's LangGraph part this week) | A console-mode call ends in a booking and a WhatsApp confirmation | Not started |
| Dec 29–31 | Desklyn sprint, launch: 200 simulated calls (local caller model, local voices, noise at 8 kHz); CI eval gate; deploy to LiveKit Cloud and AWS Mumbai; failure drills | Simulation design, judge calibration, reading traces, fallbacks | Report: task success, p95 latency, false-interruption rate, cost per minute; drill video recorded. **Desklyn interview-ready** | Not started |
| Jan 1–10 | Go live: sign the first pilot clinics with the browser test call as the demo, then start KYC for the Plivo number (Exotel as backup) and connect it to LiveKit SIP once KYC clears; overflow forwarding from your own phone; recording notice, data deletion and business FAQ onboarding; anything cut from the sprint. Side task (3 h): visit clinics and salons | SIP, call forwarding, Indian telephony rules, DPDP basics | 3 pilots signed; a real phone call books a slot once the number is live (the pilot start depends on how fast KYC clears) | Not started |
| Jan 11–17 | Pilots live (about 8 h a week: daily call review and fixes). Growth: every number computed in code; eval set grown to 150 questions with a held-out split; multilingual embedding test | Eval design: guard precision and recall, faithfulness, why models miscount | Eval report with question count; numeric faithfulness 99%+ | Not started |
| Jan 18–24 | Pilots. Growth: FastAPI and Next.js replace Streamlit; Docker; CI eval gate from your starter; README and demo video | CI eval gates, Docker | Public repo, CI green, demo posted, resume line updated. **Growth interview-ready** | Not started |
| Jan 25–31 | Pilots end and convert to paid; billing live; failed pilot calls turned into new test cases | Turning real failures into evals | **First paying customers** | Not started |
| Feb 1–7 | RTO: a 50-line state machine by hand first, then the core graph with routing and `Send` risk checks. From here, about 3 h a week supporting paying customers | Supersteps, reducers, why graphs | 50 seeded orders routed correctly | Not started |
| Feb 8–14 | RTO: WhatsApp `interrupt()` loop with the Postgres checkpointer | Durable execution, idempotency | Kill the server mid-chat: it resumes with no duplicate message | Not started |
| Feb 15–21 | RTO: subgraphs, Shopify tools, address fix, `Command` | Subgraph state, tool design | An address fix lands in Shopify | Not started |
| Feb 22–28 | RTO: ops approvals, live dashboard with `useStream`, time travel | Human-in-the-loop patterns, stream modes | Approve in the UI and watch the run continue | Not started |
| Mar 1–7 | RTO: failed-delivery batches with `Send` fan-out, timeouts, retries, caching, several interrupts at once | Fan-out and fan-in, retries vs compensation | 20 failed deliveries handled in one batch | Not started |
| Mar 8–14 | RTO: long-term memory, runtime context, double-texting, two stores side by side | Short- vs long-term memory, concurrency | A returning buyer's second order uses what the agent remembered | Not started |
| Mar 15–21 | RTO: simulated-buyer evals, guardrails, deploy, demo. MCP server, Functional API report and graceful shutdown only if time is left | Eval and safety design | **RTO Shield interview-ready**; demo posted | Not started |
| Mar 22–28 | Buffer: catch up, polish the three READMEs and your resume, focused job applications | — | Every repo has an architecture diagram, eval numbers and a demo | Not started |

**After March:** exams first. Then build only what customers ask for: more Desklyn pilots, RTO pilots, or the Growth Assistant as a paid SaaS.

**How to really learn it, without extra time**

- **Build it raw once.** The Day 2 frameworkless voice loop and the Feb 1 hand-written state machine show you exactly what LiveKit and LangGraph do for you.
- **AI writes boilerplate; you own the core.** The booking engine, call rules, graphs and guards are yours. Rewrite AI output until you could rebuild it without help.
- **Read traces for 20 minutes a week.** That is where you see what really happens.
- **Break it on purpose** once it runs: kill a provider, add noise, send duplicates.
- **Friday note:** one page in the repo on how it works, what broke and the numbers. If you can't explain it, you don't know it yet. The note becomes your README, your post and your interview answers.

**Rules against over-planning**

- **Monday, 15 minutes:** pick the week's "done when". No other planning; the plan is done.
- **New ideas go in later.md,** not into this week.
- **No new courses.** Learn from the docs in the week you need it.
- **Job applications: 1 hour on Sundays,** using your newest demo; more in the buffer week.
- **Fewer hours than planned?** Keep the depth and the order, and let the dates slide.

## Team and operating rhythm

**Your biggest gap is selling, not code.** Find a co-founder or partner who will walk into clinics and salons with you; their first job is booking 10 demos while you build.

- **Part-time help:** one or two juniors, paid hourly, to review calls and label eval data. Call review is the highest-leverage work in the first pilots.
- **Monday:** metrics review per product (calls handled, task success, cost per unit, p95 latency, pilot status).
- **Wednesday:** customer visits and calls.
- **Friday:** ship, record a short demo, post it on LinkedIn and X.
- **Monthly:** one failure drill per live product.
- **Records:** a short decision record in the repo for every hard-to-reverse choice, and a postmortem for every incident a customer notices.
- **Pace:** the plan assumes about 7–8 focused hours a day to Dec 31, then 25–30 a week. Exam months will roughly halve that; plan around them instead of pretending they won't happen.

## What we will not do

- **No microservices or Kubernetes** inside any product until one server truly isn't enough.
- **No training our own speech or language models,** and no fine-tuning in year one. Prompts, retrieval, evals and routing come first.
- **No outbound cold calling or bulk calling.** Outbound only for opted-in reminders, after checking TRAI's rules.
- **No medical advice** and **no card numbers by voice,** ever.
- **No unofficial Instagram or WhatsApp automation:** no scraping, unofficial APIs or bulk DMs. Official APIs only.
- **No custom one-off builds** for a single customer. Every customer difference is a setting, not a fork.
- **No Streamlit or local FAISS files** in production.
- **No second Desklyn vertical** before the first one passes sell-ready.

## Open questions only you can answer

1. **Hours per day to Dec 31:** can the sprint get 7–8 focused hours a day alongside college and the job hunt? If not, the cut list in the Desklyn plan decides what moves to January.
2. **Who sells with you?** A co-founder or partner for demos and onboarding.
3. **Business registration:** proprietorship, LLP or private limited? Phone-number KYC, Meta business verification and Razorpay all need business documents, so decide it before the first pilot clinic signs.
4. **Warm leads:** clinics, salons or D2C brands you know personally who would pilot.
5. **Budget for the first three months:** numbers, API credits and servers.
6. **Brands:** one company with three product brands, or three separate brands? My recommendation is one legal entity with three product brands. Verifications happen once, and each product still sells and demos on its own.

## Sources

- [Plivo: LiveKit voice agents on India telephony](https://www.plivo.com/livekit/)
- [Plivo: LiveKit SIP trunking guide (India region requirement)](https://plivo.com/docs/sip-trunking/Livekit)
- [Plivo: SIP trunking pricing](https://plivo.com/sip-trunking/pricing/cn)
- [Plivo: LiveKit + Plivo comparison and India AI agent pricing](https://www.plivo.com/compare/livekit-plivo)
- [LiveKit Cloud pricing](https://livekit.com/pricing)
- [LiveKit pricing docs and startup program](https://docs.livekit.io/cloud/pricing/)
- [LiveKit: LangChain and LangGraph integration](https://docs.livekit.io/agents/models/llm/langchain/)
- [Sarvam + LiveKit](https://www.sarvam.ai/integrations/livekit)
- [Sarvam API pricing](https://sarvam.ai/api-pricing)
- [Caller.Digital: voice AI pricing in India 2026](https://caller.digital/blog/voice-ai-india-pricing-cost-breakdown)
- [AiSensy: WhatsApp pricing update, October 2026](https://m.aisensy.com/blog/whatsapp-pricing-update-october-2026/)
- [Meta: become a WhatsApp Tech Provider](https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/get-started-for-tech-providers)
- [Meta: WhatsApp Embedded Signup](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/overview/)
- [Meta: Instagram API with Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login)
- [Meta: App Review for Instagram API](https://developers.facebook.com/docs/instagram-platform/app-review)
- [Meta: Instagram app setup (App Review, data deletion URL)](https://developers.facebook.com/documentation/development/create-an-app/other-app-types/instagram-apis)
