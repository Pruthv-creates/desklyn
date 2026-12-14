# AI Production Playbook: 3 Projects

Dec 8, 2026 · Pruthvi

> **Background for the Desklyn repo.** Production standards shared by the three products: evals, guardrails, abuse limits, cost, fallbacks, scaling, CI/CD, data retention, observability and security. It was exported on Dec 14 from the claude.ai doc of Dec 8; "Desklyn" and "voice receptionist" there mean Desklyn. For Desklyn's own layout, stack and plan, `docs/DESKLYN.md` wins: for example, Desklyn uses a uv workspace (shared/, agent/, api/, worker/, evals/) rather than the app/ layout below, and its live call reaches providers through LiveKit's fallback adapters, as `docs/company/cto-decisions.md` allows.

Three separate products, each in its own repo and each built to this standard. Start every repo from the same small production starter (model-call wrapper, limits, guardrails, eval harness, CI) instead of rebuilding those parts each time. Build order and scope for each product are in `docs/company/cto-decisions.md`.

## The request path in each product

Each product runs its own copy of this path. The top box is whichever product you are building; everything below it is the starter template plus that product's code.

## Repo layout and the production starter

**Product code never calls a model provider directly.** In each repo, every model call goes through one module, so limits, caching, fallbacks, guardrails, tracing and cost logging live in one place. Build it once in a template repo, then copy it into each product. Each repo stays self-contained, which is also what an interviewer wants to see.

```
rto-shield/                  # same layout in desklyn/ and growth-assistant/
  app/
    api/                     # FastAPI routes and webhooks
    agents/                  # LangGraph graphs (the LiveKit agent in Desklyn)
    core/                    # copied from the starter template
      gateway.py             # complete(task, tenant, ...): routing, cache, fallbacks, cost log
      limits.py              # Redis rate limits, quotas, budgets, kill switch
      guards/                # input, output and action checks
      tracing.py             # tags every trace: tenant, prompt version, model, cost
    prompts/                 # versioned prompt files
  evals/                     # datasets, graders, simulated users
  web/                       # Next.js dashboard
  infra/                     # docker-compose, deploy scripts
  .github/workflows/ci.yml   # copied from the starter template
```

| Component | Use | What you write yourself |
| --- | --- | --- |
| Model calls | LiteLLM's router inside the app: one interface for every provider, fallbacks, retries, cost tracking. Its [proxy](https://docs.litellm.ai/docs/simple_proxy/) adds per-key budgets and dashboards later if you need them | Which task uses which model tier; per-plan quotas in your own database |
| Agent runtime | LangGraph + LangChain `create_agent` [built-in middleware](https://docs.langchain.com/oss/python/langchain/middleware/built-in) (call limits, fallbacks, retries, PII) | The product graphs |
| Voice runtime (Desklyn) | [LiveKit Agents](https://docs.livekit.io/agents/logic/fallback-strategies/): fallback adapters for speech-to-text, model and text-to-speech; SIP telephony | Call flows, transfer rules |
| Tracing + evals | LangSmith | Datasets, graders |
| Data | Postgres + pgvector with row-level security, Redis | Schemas, retention jobs |

One catch: LangChain's built-in middleware is wired into agents made with `create_agent`. In a hand-built LangGraph graph (like RTO Shield's top level), enforce the same limits inside your nodes or in `core/gateway.py`.

## Evals

**No change to a prompt, model, tool or graph merges unless the evals show quality held and cost did not jump.** Evals are tests you run on every change, not a report you write once.

| Layer | What it checks | How | When |
| --- | --- | --- | --- |
| Unit tests | Plain code: parsers, routing rules, tools, limits | pytest with recorded model responses, so tests make no paid calls | Every commit |
| Step evals | One model step: intent accuracy, extraction accuracy, answer faithfulness, tone | 50–200 labelled examples per step; code graders first, an LLM judge with a rubric second | Every PR that touches prompts, models, tools or graphs |
| Simulated users | Whole conversations, calls or workflows: task success, turns taken, policy breaks | LLM-played users with personas: confused, angry, prankster, never replies, talks over the agent | Nightly and before each release |
| Trajectory rules | The path the agent took: no refund without approval, emergencies always transferred, message caps respected | Assertions on traced tool calls | With every simulation run |
| Red team | Jailbreaks, prompt injection, data leaks, abuse | [promptfoo](https://promptfoo.dev/docs/integrations/ci-cd/) `redteam run` (open source) plus your own attack list | Weekly and before each release |
| Online evals | Live quality | Auto-grade a 5–10% sample of production traces; collect thumbs and corrections | Continuous |

**Rules that make evals trustworthy**

- **Check the judge before trusting it.** Grade 30–50 examples yourself; use the LLM judge only where it agrees with you.
- **Keep a held-out set** you never tune prompts against, so scores are honest.
- **Report quality, cost per item and p95 latency side by side** in every run. A cheaper model that holds the score is a result you can quote in interviews.
- **Datasets live in the repo** as JSONL with a changelog. Every production bug becomes a new test case.
- **For voice, mix in real calls.** Simulated callers tend to be too cooperative, so add real recordings (with consent, PII masked).

## Guardrails

**Guardrails are code that runs on every request, not sentences in a prompt.** Put checks at three points: what comes in, what goes out, and what the agent is allowed to do.

| Checkpoint | What to check | How |
| --- | --- | --- |
| Input | Max length; Unicode cleanup; PII masked before it reaches the model; abusive content flagged; known jailbreak patterns flagged | `PIIMiddleware` or Microsoft Presidio; a cheap moderation model |
| Output | Parses into your Pydantic schema (one retry, then fallback); policy checks (no medical advice, no unapproved discounts, no made-up prices); factual answers come only from your own data, otherwise "let me check with the team" | Pydantic, plain rule checks, a small judge model only where rules can't decide |
| Actions | Tools split into read, write and money tiers; write and money tools check limits in code; human approval above thresholds; max model calls and tool calls per run | `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`, LangGraph interrupts |

**Map every defence to the OWASP Top 10 for LLM Applications (2026 edition).** Interviewers recognise this list, and it doubles as your security checklist.

| OWASP risk | Your defence |
| --- | --- |
| LLM01 Prompt injection | User, web and tool text is treated as data. The model never decides permissions, prices or recipients; tools validate every argument |
| LLM02 Sensitive information disclosure | PII masked in prompts, logs and traces; a tenant filter on every query |
| LLM03 Excessive agency | Smallest tool set per agent; read/write/money tiers; approvals |
| LLM04 Supply chain | Pinned dependencies, `pip-audit` and `npm audit` in CI, only providers and MCP servers you trust |
| LLM05 Data and model poisoning | Only reviewed content enters knowledge bases and eval sets; who added what is logged |
| LLM06 Unbounded consumption | Rate limits, quotas, budgets, step limits, max tokens (next section) |
| LLM07 Misinformation | Answers grounded in your data, with sources; a clear "I don't know" path; faithfulness evals |
| LLM08 Hidden context exposure | No secrets or other tenants' data in prompts; assume the system prompt can leak |
| LLM09 Vector and embedding weaknesses | Tenant filter on every vector search; no index shared across customers |
| LLM10 Improper output handling | Never execute or render model output unchecked; validate before writing to the database, Shopify or a calendar |

OWASP also publishes a separate Top 10 for Agentic Applications; skim it once RTO Shield's agents can take real actions.

## Abuse prevention and rate limiting

**Every rupee of model spend must trace back to a known, verified, rate-limited user.** No anonymous endpoint ever reaches a model.

| Layer | Limit | Tool | What the user sees |
| --- | --- | --- | --- |
| Edge | Per-IP rate limits, bot protection, CAPTCHA on sign-up and free trials | Cloudflare WAF and rate-limiting rules, Turnstile | A challenge or HTTP 429 |
| Account | Email or phone verification; one free trial per verified phone or business; disposable emails blocked | Supabase Auth or Clerk | Must verify before the first AI action |
| API | Per-user request limits; per-tenant cap on concurrent jobs and live calls | Redis sliding window or token bucket | 429 with `Retry-After` |
| Plan quota | Monthly units per plan: orders handled, call minutes, posts generated | Counters in Postgres, checked before work starts | An upgrade prompt |
| Model spend | Daily ₹ budget per tenant, checked before every model call | Your own budget table in Postgres and Redis | Degraded mode; you get an alert |
| Per request | Max input size, max output tokens, max agent steps, max call length | Middleware and your own code | A polite cut-off |

**Also build these**

- **Dedupe and coalesce.** The same request twice within a few seconds gets the in-flight or cached result; webhooks are deduped by event id. This is the same idempotency pattern you used for payouts at Sponzo.
- **Kill switches.** One flag per feature and per tenant that stops all AI work instantly.
- **Spend anomaly alerts.** A tenant spending several times its normal daily amount gets throttled automatically, and you get a message.
- **Voice: toll fraud is your biggest money risk.** Fraudsters get your app to place calls to premium international numbers they earn from (IRSF). Turn off every international and high-risk destination in your telephony provider's geo permissions, never let a user type in a number for the agent to call without verifying it, and cap call minutes per tenant per day. A real voice AI demo left open on the internet ran up [about $982 of fraudulent calls](https://www.twilio.com/en-us/blog/developers/best-practices/secure-voice-agent-demos).
- **Social: enforce platform limits yourself.** Instagram caps each account at [100 API-published posts per rolling 24 hours](https://developers.facebook.com/documentation/instagram-platform/content-publishing), and Meta recommends apps enforce that cap in their own scheduler. Also cap regenerations per plan so free users cannot burn image-generation credits.

## Cost per call

**Pick one cost number per product, show it on the dashboard, and push it down while evals guard quality.**

| Product | Cost unit | What goes into it |
| --- | --- | --- |
| RTO Shield | ₹ per order handled | Model tokens + WhatsApp conversation charges |
| Voice receptionist | ₹ per call minute | Telephony + speech-to-text + model + text-to-speech |
| Social growth assistant | ₹ per active user per month | Model tokens + image/video generation + platform API calls |

**Techniques, roughly in order of payoff**

1. **Skip the model when you can.** Buttons, regex and rules handle the obvious cases ("1 = confirm"); only messy input reaches a model.
2. **Cascade models.** Each task uses the smallest model that passes its evals; escalate to a bigger one only on low confidence.
3. **Lay prompts out for caching.** Static parts first (system prompt, tool definitions, examples, knowledge), changing parts last. On Anthropic's API, [cache reads cost a tenth of the normal input price on most models](https://platform.claude.com/docs/en/about-claude/pricing), and a 5-minute cache write pays for itself after one reuse.
4. **Batch anything that isn't live.** Nightly NDR batches, weekly content calendars, analytics reports and eval runs go through batch APIs. Anthropic's Batch API is 50% off input and output, and it stacks with caching.
5. **Cache responses.** Exact-match cache keyed on (cleaned input, prompt version, model); cache embeddings; use semantic caching only for FAQ-style answers with a strict similarity threshold.
6. **Trim context.** Summarise long histories, retrieve fewer chunks, cap `max_tokens`, ask for short structured output.
7. **Make development free.** Build against a local model on your 48 GB Mac and run tests on recorded responses. Only CI evals and staging touch paid APIs, and each environment gets its own provider key with a hard monthly cap.
8. **Voice.** Voice activity detection so silence never goes to speech-to-text; fixed phrases (greeting, "one moment please", goodbye) pre-recorded instead of synthesised every call; short replies; hang up after a set silence; cap call length; choose speech providers by an eval on Indian accents and languages, not by price alone.
9. **Social.** Cache trend research per niche per day and share it across users in that niche; cheap image models for drafts, premium only for the final version; generate in batches.

## Outages and fallbacks

**Every provider fails sometimes. Users should get a slower or simpler answer, never an error.**

**Rules for every external call**

1. **Timeout on everything:** HTTP clients, model calls, and LangGraph 1.2's per-node `timeout=`.
2. **Retry only what can succeed on retry:** 429s, 5xx errors and timeouts, with exponential backoff and jitter, respecting `Retry-After`, at most 2–3 attempts.
3. **Circuit breaker per provider:** after repeated failures, skip that provider for a cool-down period and go straight to the fallback.
4. **Fallback chain:** primary model → similar model from another provider → smaller model → a plain-code path with no model. Every fallback model must pass the same evals.
5. **Idempotency keys on every write,** so retries never double-message, double-book or double-charge.
6. **Acknowledge webhooks immediately, process later:** return 200, put the event on a queue; failed jobs go to a dead-letter queue with a replay script.

**Where each fallback lives:** LiteLLM router fallbacks in core/gateway.py; `ModelFallbackMiddleware` and `ModelRetryMiddleware` inside LangChain agents; [LiveKit's `FallbackAdapter`](https://docs.livekit.io/agents/logic/fallback-strategies/) for speech-to-text, model and text-to-speech in voice; LangGraph `RetryPolicy`, `error_handler=` and checkpoints for long-running graphs.

**Degraded mode per product**

| Product | When the models are down |
| --- | --- |
| RTO Shield | Send a WhatsApp template with quick-reply buttons (Confirm / Cancel / Change address); plain code handles the taps; risky orders wait in the ops queue |
| Voice receptionist | A short pre-recorded message, then transfer to the front desk; if nobody picks up, take a name and number and send a booking link by SMS or WhatsApp |
| Social growth assistant | Queue generation jobs and notify when done; show cached analytics and saved drafts; scheduled posts keep publishing because they are already generated |

**Practise failure.** Once a month in staging: revoke the primary model key, inject 429s, kill a worker mid-run, restore Postgres from a backup. Record each drill as a short video; it makes a strong demo.

## Scalability

**Keep web servers stateless and push slow work onto queues, so scaling means adding workers.**

- **Stateless API.** Everything lives in Postgres and Redis, so you can run one copy or ten behind a load balancer.
- **Queues for slow or bursty work.** Model calls, batch jobs and post generation go through a queue (arq, Celery or Dramatiq, or the LangGraph Agent Server's own task queue). Queue depth is your scaling signal.
- **Backpressure.** When queues get too deep, new low-priority work gets 429 with `Retry-After` instead of taking the system down.
- **Database.** Connection pooling (PgBouncer or Supabase's pooler); indexes on `tenant_id` + `created_at`; pagination everywhere; archive old event rows.
- **Multi-tenancy.** `tenant_id` on every row, Postgres row-level security (you already know this from Sponzo), a tenant filter on every vector search, and per-tenant namespaces in LangGraph's long-term store.
- **Voice.** Each live call holds an agent worker for its whole length, so capacity equals concurrent calls. LiveKit Agents hands calls to a pool of workers; cap concurrent calls per tenant.
- **Load test before you claim it scales.** k6 or Locust for APIs and webhooks; many simulated callers at once for voice. Report p50, p95 and p99, and keep ramp-up numbers separate from steady-state numbers.

**Write your targets (SLOs) in each README.** These are targets you choose, then prove with load tests:

| Target | RTO Shield | Voice receptionist | Social growth assistant |
| --- | --- | --- | --- |
| Speed | First WhatsApp message within 1 minute of the order | p95 under about 1 second from caller stopping to agent speaking | First draft streaming within a few seconds |
| Availability | 99.5% monthly for the API | 99.5% monthly, with the front-desk transfer as backup | 99.5% monthly |
| Webhooks | 99% acknowledged within 1 second | Telephony events acknowledged within 1 second | Platform callbacks acknowledged within 1 second |

## CI/CD

**The same GitHub Actions workflow in every repo, copied from the starter, with an eval gate for anything that changes AI behaviour.**

1. **Before commit (pre-commit hooks):** ruff for lint and format, mypy or pyright, eslint and prettier for the frontend, gitleaks to block secrets.
2. **Every PR:** lint, type-check, unit tests on recorded model responses, `pip-audit` and `npm audit`, Docker build. All must pass to merge.
3. **PRs that touch prompts, models, tools or graphs:** run step evals; post the score, cost and latency difference against `main` as a PR comment; fail if quality drops or cost rises past the thresholds you set.
4. **Merge to main:** build the image once, tag it with the git SHA, deploy to staging automatically, run database migrations that stay backward-compatible, then smoke tests with a few real calls to cheap models.
5. **Nightly on staging:** full eval suite, simulated users and callers, red-team run; a regression opens a GitHub issue automatically.
6. **Release to production:** manual approval or a version tag. New prompt or model versions start behind a feature flag on a small slice of traffic; roll back automatically if errors, fallback rate or cost per unit jump.
7. **After each deploy:** every trace carries the prompt version, so you can compare before and after on the dashboard.

**Environments**

| Environment | Models | Integrations | Keys |
| --- | --- | --- | --- |
| Dev (your Mac) | Local model or recorded responses | Mocks, Shopify dev store, test numbers | Separate key, tiny hard cap |
| Staging | Cheap hosted models, real fallbacks | Test numbers, sandbox accounts | Separate key, small cap |
| Production | Full routing | Real accounts | Separate key, budget alerts |

Secrets live in GitHub Environments, never in the repo.

## Data cleaning, validation and retention

**Clean data where it enters, keep only what you need, and delete on a schedule.** This covers all three meanings of "cleaning": clean inputs, clean datasets and clean code.

| Stage | What to do |
| --- | --- |
| Boundary validation | Parse every webhook, form and model output with Pydantic (Python) or Zod (TypeScript); reject or quarantine bad payloads |
| Webhook authenticity | Verify signatures (Shopify HMAC, Meta's `X-Hub-Signature-256`, your telephony provider's signature) before doing anything else |
| Normalisation | Phone numbers in E.164 format; Unicode cleaned up; whitespace and emoji spam trimmed; times stored in UTC; language detected; events deduped by id |
| Before the model | Strip HTML from scraped content, mask PII, cut to a size budget |
| Eval datasets | Remove duplicates and PII, double-check labels, balance classes, keep a held-out split |
| Retention | Raw call audio deleted after a fixed number of days; transcripts masked; logs and traces expire; an export-and-delete endpoint per user |
| Code hygiene | Formatters and linters in pre-commit, typed interfaces between packages, dead code removed in every PR |

## Observability

**If you can't see cost, latency and failures per customer, you can't run the product.**

- **Traces.** Every model and tool call is traced in LangSmith with tags: tenant, product, prompt version, model, tokens, cost, latency, whether a fallback ran, whether a guardrail fired.
- **One dashboard per product.** Requests, error rate, p50 and p95 latency per step, fallback rate, cache hit rate, guardrail trigger rate, cost per unit per tenant, eval scores over time, queue depth.
- **Alerts.** Error-rate spike, spend spike per tenant, circuit breaker open, queue backlog, voice call failure rate. Send them to your phone.
- **Logs.** Structured JSON with request id and trace id, and no raw personal data.
- **Errors.** Sentry across API, workers and frontend.
- **Uptime.** External checks on health endpoints and a simple public status page.

## Security and compliance

**Security basics**

- **Secrets** never in the repo; separate keys per environment, rotated, each with a spend cap.
- **Every request carries a user and a tenant.** Tenant filters are enforced in the data layer and row-level security, never left to the model.
- **Least privilege.** Each service and each agent tool gets only the scopes it needs (Shopify, calendar, WhatsApp).
- **Append-only audit log** of who or what changed an order, booking or post, including the agent.

**Compliance to design for now** (this is a checklist, not legal advice)

- **India's DPDP law.** The DPDP Rules were [notified in November 2025 with an 18-month phased rollout](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf), so the core duties (notice, consent, security safeguards) arrive around mid-2027, roughly when you would have paying customers. Build clear notices, consent, purpose limits, deletion and a breach plan from day one.
- **Clinics (voice).** Say it is an AI assistant at the start of the call and announce recording. Never diagnose or give medical advice. Emergency words trigger "please call 112 or 108" plus an immediate transfer to staff. Keep the minimum health information, encrypted, for a short time.
- **WhatsApp (RTO Shield).** Approved templates for messages you start, buyer opt-in, and a STOP keyword.
- **Instagram (social).** Respect the publishing cap, and set Meta's new [`is_ai_generated` flag](https://developers.facebook.com/documentation/instagram-platform/changelog) when publishing AI-made posts so they carry the AI info label.
- **Outbound calls in India** fall under TRAI's rules for commercial communication. Keep the receptionist inbound-first, and check the rules before any outbound campaign.

## Project by project

Each product is its own service; this table shows what is different about each. RTO Shield's build plan is in its own blueprint (a separate doc and repo), and build order, scope and pricing for all three are in `docs/company/cto-decisions.md`. Desklyn answers calls (busy hours, after hours or all day), gathers details, books appointments and later takes restaurant orders. The Growth Assistant is your Instagram analytics and guarded-RAG prototype, moving to a SaaS.

|  | RTO Shield | Voice receptionist | Social growth assistant |
| --- | --- | --- | --- |
| Biggest abuse risk | Fake orders and prank replies fishing for discounts | Toll fraud on outbound calls; prank calls burning minutes | Free users mass-generating content; using it to spam |
| Must-have guardrail | Discount and cancellation caps enforced inside tools | No medical advice; emergencies go to 112 or 108 plus staff; bookings only into real free slots | Brand-safety and claims check before publishing; AI label on AI-made posts; no automated DM blasts |
| Hardest thing to eval | Intent accuracy on Hinglish and regional replies | Whole calls with accents, noise and interruptions | "Good content" is subjective: a rubric judge calibrated on your own ratings, later checked against real engagement |
| Plain-code paths | Buttons for confirm, cancel, change address | Fixed menus for timings, location, fees | Templates for recurring post types |
| Metrics for your resume | % of orders resolved without a human, ₹ per order, intent accuracy | Task success %, p95 reply latency, ₹ per minute, transfer rate | % of drafts accepted without edits, ₹ per user per month, eval score |

## Build order and what to show

**Build order:** Desklyn built by Dec 31 with its first paying customers by Jan 31, Growth Assistant upgrade (Jan 11–24), RTO Shield (Feb 1 – Mar 21), a buffer week (Mar 22–28), and the Growth Assistant SaaS later if customers ask, as set in `docs/company/cto-decisions.md`. Each product reaches interview-ready before it gets sell-ready work.

**What each README shows**

- An architecture diagram and the SLO table
- An eval dashboard with real numbers, and the cost per unit
- A fallback demo video: kill the main model live and the app keeps working
- Load-test results
- One honest write-up of something that broke and how you fixed it

**Your interview line:** "Three production AI products: a real-time voice agent, a LangGraph workflow agent and an NLP analytics system with guarded RAG, each with evals, guardrails and cost controls."

## Sources

- [LangChain: built-in middleware](https://docs.langchain.com/oss/python/langchain/middleware/built-in)
- [LiteLLM AI Gateway docs](https://docs.litellm.ai/docs/simple_proxy/)
- [LiveKit Agents: fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies/)
- [Cloud Security Alliance: OWASP Top 10 for LLM Applications 2026](https://cloudsecurityalliance.org/articles/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters)
- [Anthropic pricing: prompt caching and Batch API](https://platform.claude.com/docs/en/about-claude/pricing)
- [promptfoo: CI/CD integration](https://promptfoo.dev/docs/integrations/ci-cd/)
- [Twilio: Voice Dialing Geographic Permissions](https://www.twilio.com/docs/sip-trunking/voice-dialing-geographic-permissions)
- [Twilio blog: voice AI demo hit by a traffic-pumping attack](https://www.twilio.com/en-us/blog/developers/best-practices/secure-voice-agent-demos)
- [Meta: Instagram content publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing)
- [Meta: Instagram platform changelog](https://developers.facebook.com/documentation/instagram-platform/changelog)
- [PIB: DPDP Rules, 2025 notified](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)
