# Dec 11–13: Voice

> **Archived.** An earlier Desklyn plan, from when it was called Front Desk. Kept as history only: don't plan or build from it. The current plan is `docs/DESKLYN.md`, and live status is `docs/STATUS.md`. This file is one tab of the Dec 11 "PRD and Build Guide" doc.

**Three days to a working voice agent with numbers behind every choice:** accounts and repo tonight, a voice loop from scratch and then in LiveKit on Saturday, and speech, interruption and cost measurements on Sunday.

## Day 1 · Fri Dec 11: Setup and paperwork

**Tonight: every account open, phone-number KYC submitted, and a repo whose CI passes.** Paperwork goes first because it's the only part of the plan you can't speed up.

**Learn first (30 min)**

- How a call reaches software: phone network → carrier → SIP trunk (Plivo) → LiveKit's SIP service → a room the agent joins. Read [Plivo's LiveKit SIP guide](https://plivo.com/docs/sip-trunking/Livekit).
- Why the LiveKit project must use the India region: calls involving Indian numbers fail otherwise (same guide).

**Do (not code)**

1. Ask Plivo support which documents they accept for an Indian number, and submit KYC today with what you have.
2. Open accounts: LiveKit Cloud (India region), Sarvam, Groq, Supabase (Mumbai), a Meta developer app with the WhatsApp test number, Sentry, LangSmith, and a private GitHub repo.
3. Install uv, LiveKit CLI 2.19 or later (simulations need it), Docker Desktop, Node 22+ with pnpm, Ollama and gitleaks.

**Build with Claude**

```text
I'm building Front Desk AI, an AI voice receptionist for Indian clinics. I'm learning, so work in teaching mode as described in the CLAUDE.md I'll paste.

Create the monorepo skeleton:
- A uv workspace (Python 3.12) with members shared, agent, api, worker and evals. Each has a src layout, a tests/ folder and one passing smoke test.
- web/ with only a README for now (Next.js comes on Dec 26).
- infra/docker-compose.yml with Postgres 16 and Redis 7 for local development.
- Tooling: ruff (lint and format), mypy (strict for shared and api), pytest with pytest-asyncio, pre-commit hooks for ruff, mypy and gitleaks.
- GitHub Actions on every pull request: ruff, mypy, pytest (with Postgres and Redis service containers) and gitleaks.
- .env.example listing every key we'll need (LiveKit, Sarvam, Groq, Supabase, WhatsApp, Sentry, LangSmith) with a comment per key. .env stays in .gitignore.
- CLAUDE.md from the text I paste below, with the Commands section corrected to match what you build.

Show me the plan and the file tree first; write nothing until I approve. Afterwards, explain what each tool catches and why it runs in CI as well as locally.
```

**By hand:** export this doc's PRD and Tech design tabs as Markdown into `docs/PRD.md` and `docs/ARCHITECTURE.md`. Write `docs/notes/day01.md` with the call path drawn from memory.

**Done when:** KYC is submitted, keys are in `.env`, Docker gives you Postgres and Redis, and CI passes on the first pull request.

**Explain it back**

- **What is a SIP trunk, and why do we need one?** SIP is the protocol that sets up and ends calls over the internet. A trunk is the carrier's link between the phone network and our system: Plivo owns the Indian number and sends each incoming call to LiveKit as a SIP invite.
- **Why a monorepo with a uv workspace?** Agent, API and worker share the same Pydantic models and one CI, so a schema change lands everywhere at once. The cost is slower CI as it grows; path filters fix that later.
- **Why run gitleaks before every commit?** A leaked Groq or WhatsApp key costs money or lets someone message patients as you. Blocking it locally is cheaper than rotating keys after a push.

**Watch out:** never put real patient data into free tiers that train on what you send. Keep a list of every account and where its key lives; you'll rotate them before launch.

## Day 2 · Sat Dec 12: A voice loop from scratch, then LiveKit

**By lunch, a voice loop with no framework where you've timed every stage; by evening, the same agent in LiveKit with a passing test.** Building it raw once shows you exactly what LiveKit does for you.

**Learn first (45 min)**

- The cascaded pipeline: voice activity detection → speech-to-text → model → text-to-speech, streaming at every step. Time to first token is not time to first audio.
- End-of-turn detection is the hardest problem in voice: too eager and the agent talks over people; too slow and it feels dead.
- [LiveKit Agents docs](https://docs.livekit.io/agents/) and [startup modes](https://docs.livekit.io/agents/server/startup-modes/): console, dev and start.

**Build with Claude: morning, the raw loop**

```text
Teaching mode. In experiments/raw_loop/ (outside the packages), build a minimal voice loop on my Mac with no voice framework:
1. Capture the mic with sounddevice at 16 kHz mono.
2. Detect speech start and end with Silero VAD (end of turn = 600 ms of silence).
3. Transcribe the utterance locally with mlx-whisper (small model).
4. Stream a reply from Groq's OpenAI-compatible API (model openai/gpt-oss-20b, low reasoning effort), printing tokens as they arrive.
5. Speak the reply with Sarvam TTS, or with macOS `say` when I pass --offline.
Log per turn, in ms: speech_end, stt_done, llm_first_token, llm_done, tts_first_audio, playback_start.
One commented file under 200 lines. Then tell me which stage dominates and three ways to cut it.
```

Run it ten times and write the numbers in `docs/notes/latency.md`.

**Build with Claude: afternoon, LiveKit**

```text
Teaching mode. In agent/, build our first LiveKit Agents voice agent in Python. First read the current LiveKit Agents docs and Sarvam's LiveKit integration page, and follow today's API exactly, not older examples.
- STT: Sarvam saaras:v4 (code-mixed Hindi and English). LLM: Groq openai/gpt-oss-20b with low reasoning effort. TTS: Sarvam bulbul:v4-flash with an Indian voice.
- Noise cancellation: BVC Telephony. Turn handling: Silero VAD, the LiveKit turn detector, and adaptive interruption handling.
- Instructions: a polite receptionist for "Demo Dental Clinic" that greets, says it's an AI assistant, asks how it can help and replies in the caller's language. No tools yet.
- It must run in console mode so I can talk to it from my terminal.
- agent/tests/test_greeting.py using LiveKit's unit-test helpers (session.run, result.expect): the first reply greets and offers help, judged against an intent.
Explain every AgentSession setting you use and its tradeoff. Plan first.
```

**By hand:** write the agent's first instructions yourself (8–10 lines), then ask Claude to critique them for a phone call.

**Done when:** the raw loop prints per-stage latency, the console agent holds a two-minute Hinglish conversation, and the test passes.

**Explain it back**

- **The agent replied before I finished. Why, and what fixes it?** A pause looked like the end of the turn. A turn-detector model judges whether the words so far form a finished thought ("mera naam hai…" doesn't), so the agent waits longer after incomplete phrases.
- **What happens when the caller interrupts?** The agent stops audio, cancels the pending reply and keeps only the words the caller actually heard in the chat history, so the model never believes it said something nobody heard.
- **Why stream every stage?** Delays add up. Streaming lets speech start on the first sentence while the model is still writing the rest.
- **What did the raw loop show you that LiveKit hides?** Name the stage that dominated your timings, and what LiveKit does about it.

**Watch out:** use headphones, or the agent hears itself on your laptop speakers and interrupts itself. Your Mac records at 48 kHz while phones send 8 kHz; tomorrow tests at 8 kHz.

## Day 3 · Sun Dec 13: Speech bake-off, interruptions and cost per minute

**Choose the speech stack and turn settings with numbers, and know your cost per minute.** This replaces the light day the plan first had here.

**Learn first (30 min)**

- Word error rate = (substitutions + deletions + insertions) ÷ words in the reference. For bookings, accuracy on names, dates and digits matters more than the average.
- Phone audio is 8 kHz narrowband; a model that's great on laptop audio can fail on calls.
- Two ways to find turns: Sarvam's own end-of-speech with no separate VAD ([Sarvam + LiveKit](https://www.sarvam.ai/integrations/livekit)), or Silero VAD + turn detector + [adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/), which needs a VAD.

**Build with Claude: the bake-off**

```text
Teaching mode. Build evals/speech_bakeoff/:
- Input: data/clips/*.wav plus transcripts.csv (file, reference_text, has_digits, has_names). I'll record 30 Hinglish booking requests with dates, times, names and phone numbers, from at least 3 speakers.
- For each clip, make an 8 kHz mono copy and a noisy copy (fan or traffic noise mixed at 10 dB SNR).
- Run three STT options on both copies: Sarvam saaras:v4, one alternative streaming STT you recommend for Hinglish (justify it), and local mlx-whisper.
- Compute WER and CER with jiwer after one consistent normalisation (case, punctuation, digits vs words), plus separate accuracy for digits and names, plus latency per clip.
- Write evals/reports/speech_bakeoff.md and a CSV. One command reruns everything; cache API results.
Explain how normalisation choices change WER.
```

**Build with Claude: turns and cost**

```text
Teaching mode. In agent/:
1. Collect LiveKit metrics per turn (end of utterance, LLM time to first token, TTS time to first byte) and usage (audio seconds, tokens, characters). At session end, print a cost-per-minute breakdown using rates from config/rates.yaml in paise per unit.
2. Make two session configs. A: vad=None with turn detection from Sarvam's STT, as Sarvam's integration page recommends. B: Silero VAD, the LiveKit turn detector and adaptive interruptions.
3. Create evals/audio_cases/: 10 scripted 8 kHz clips: "haan" and "hmm" while the agent talks (must not interrupt), a real interruption ("nahi nahi, kal nahi, parso"), a cough, a TV in the background, a mid-sentence pause ("mera naam… Rahul hai").
Show me how to run both configs against the cases with the LiveKit CLI agent debugger, then fill a pass/fail table for A and B.
```

**By hand:** record the 30 clips (ask family and friends), and write `docs/adr/001-speech-stack.md`: context, options, numbers, decision, consequences.

**Done when:** the bake-off report is committed, one config passes the 10 audio cases (or each failure has a written fix), and cost per minute is ₹2.5 or less, or there's a written plan to get there.

**Explain it back**

- **The STT gets a phone number wrong. What then?** Never trust STT alone for entities: read digits back in groups, confirm, switch to keypad entry after a second miss, and send the booking in writing on WhatsApp.
- **Why test at 8 kHz?** Real calls are narrowband, so 16 kHz tests overstate accuracy.
- **Config A or B: which did you pick, and why?** Quote your numbers for speed against false interruptions.
- **How do you compute cost per minute?** Metered usage per call times each provider's rate (phone line, STT, model, TTS, LiveKit), divided by call minutes. Never estimate what you can meter.

**Watch out:** run only one noise filter; stacking two degrades the audio. Adaptive interruptions are free once deployed to LiveKit Cloud, but local use counts against a monthly allowance.
