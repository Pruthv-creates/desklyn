---
description: Start a Desklyn build day in pairing mode. Usage /day 2
argument-hint: "[day-number]"
disable-model-invocation: true
---

We're starting Day $ARGUMENTS of the Desklyn build. If no day number was given, use the day under "Today" in docs/STATUS.md.

1. Read docs/STATUS.md, that day's section in Part 4 of docs/DESKLYN.md (the heading starts with "#### Day $ARGUMENTS "), and my latest note in docs/notes/. Open other parts of the guide only when the day needs them.
2. If the previous day isn't finished in STATUS.md, say what's left and suggest finishing it first.
3. Check in, in three or four lines: today's goal, how it builds on what exists, and anything in the day's plan that looks outdated. For LiveKit, Sarvam, Groq, Supabase or Meta, check their current docs rather than memory.
4. Teach the day's "Learn first" ideas in plain words, with one small example each. Then ask me one question to check I've got it, and wait for my answer before planning.
5. Plan the day's first "Build with Claude" prompt as numbered steps of under ~150 changed lines each. Mark the piece I'll write myself as a TODO(human). Name the branch (day-NN-topic, like day-02-voice-loop) and give me the git commands to create it. Then wait for my go-ahead.
6. Build one step at a time, following CLAUDE.md. After each step, run the tests, show the output and stop for my review.
