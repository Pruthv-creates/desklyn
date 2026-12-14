# Dec 28–31: Evals and launch

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**Prove it works with numbers, put it in production, break it on purpose, and ship v1.0.**

## Day 18 · Mon Dec 28: Eval harness

**Simulated callers that grade the agent on what actually happened in the database, not on how the transcript sounds.**

**Learn first:** [LiveKit simulations](https://docs.livekit.io/testing/simulations/): scenarios with `instructions`, `agent_expectations` and `userdata`; text runs (cheap, no speech) against audio runs (the full pipeline, metered higher); samples and pass rates; an `on_simulation_end` callback that can fail a run on final state. They need LiveKit CLI 2.19+ and Agents 1.6.6+.

**Build with Claude**

```text
Teaching mode. Build our eval setup on LiveKit simulations. Read the simulation docs first and use the current CLI flags.
- evals/scenarios.yaml with 10 caller types: elderly Hindi speaker, fast Hinglish speaker, noisy street, changes their mind, wrong number, emergency, abusive caller, asks for medical advice, reschedules from an unknown number, prompt injector. Each has instructions, agent_expectations and userdata that seeds a test business.
- An on_simulation_end check that fails a run when the database disagrees with the expected outcome (booking created, moved, cancelled, or nothing) or when a rule broke.
- A free local path for iterating: a caller played by a local Ollama model over text, with the same scenarios and checks.
- A report script: task success by caller type, rule breaks, and for audio runs p50 and p95 latency, turn-taking and word error rate.
- Self-test: 5 scenarios with known outcomes graded correctly.
```

**Done when:** the self-test passes and one text run over all 10 caller types completes.

**Explain it back**

- **Why grade the database instead of the transcript?** A call can sound perfect and still book the wrong slot. The database is what actually happened.
- **How do you trust an LLM judge?** Compare it with 30 calls you labelled yourself, measure how often they agree, and use judges only for fuzzy qualities like tone.

## Day 19 · Tue Dec 29: 200 simulated calls and the CI gate

**Numbers you can quote, and a gate that stops regressions from merging.**

**Build with Claude**

```text
Teaching mode.
1. Run 200 text simulations (20 samples per caller type) and 50 audio simulations (5 per type). Keep 20% of the runs as a held-out set I don't look at while fixing.
2. Group failures by cause, fix the top 5, rerun the failures, then rerun everything.
3. CI: 20 text scenarios on every pull request; the full text set plus audio runs nightly; block a merge when task success drops more than 3 points or any rule breaks.
Show me the numbers before and after the fixes.
```

**Done when:** task success is 90% or more with zero rule breaks, and the report is committed.

**Explain it back**

- **Your eval says 92%. Why should I believe it?** 200 runs across 10 caller types, graded on database state, with failures listed by cause and a held-out set nobody tuned on.
- **Evals cost money. How do you keep CI fast and cheap?** Text scenarios on every pull request; audio only nightly and before a release.

## Day 20 · Wed Dec 30: Deploy and load test

**Front Desk running in production, with a runbook.**

**Build with Claude**

```text
Teaching mode. Deploy:
- The agent to LiveKit Cloud (India region), following the current agent deployment docs, with secrets in LiveKit's secret store.
- API and workers on one AWS EC2 instance in Mumbai with Docker Compose and Caddy for TLS: health checks, restart policies, logs shipped. Dashboard on Vercel; Supabase in Mumbai.
- If KYC is done: the Plivo number into a LiveKit inbound trunk with a dispatch rule, then test conditional forwarding from my phone.
- GitHub Actions: build images, run migrations and deploy on a tag.
- k6: 50 requests a second on availability and hold for 5 minutes (zero errors, p95 under 300 ms), plus 10 simultaneous simulated calls.
- docs/runbook.md: deploy, roll back, rotate keys, and what to check when calls fail.
```

**Done when:** a production smoke call books a slot and the load test meets its targets.

**Explain it back**

- **Why not Kubernetes?** One instance with Compose handles 10 simultaneous calls. Kubernetes adds operations work we can't justify yet, and a stateless API moves easily later.
- **How do you roll back safely?** Images are tagged per release, and migrations are backward-compatible (expand first, contract later), so the previous image still runs on the new schema.

## Day 21 · Thu Dec 31: Failure drills, README and v1.0

**Prove Front Desk fails gracefully, then ship v1.0.**

**Build with Claude**

```text
Teaching mode. Run and record these drills, scripted where possible, and write the results in docs/drills.md:
1. Kill speech-to-text mid-call: the backup STT continues.
2. Make the model provider return errors: the backup model answers.
3. Break text-to-speech: pre-recorded phrases still play and the backup voice takes over.
4. Stop the API: the agent apologises and takes a message into the outbox, and the owner sees it once the API is back.
5. Stop Redis: calls are still answered and an alert fires.
Then write README.md: what it does, the architecture diagram, how a call flows, eval numbers, latency, cost per minute, drill results, how to run it locally, and the main tradeoffs. Tag v1.0.0.
```

**Done when:** the drill videos are recorded, the README has real numbers, and v1.0.0 is tagged. **Front Desk is interview-ready.**

**Explain it back:** the final mock interview. Give the 2-minute story from the Interview prep tab without notes, then take any question.
