# Day 1 · Mon 14 Dec 2026: Setup

## What I did

- Created the GitHub repo and the LiveKit Cloud project. The keys live outside the repo.
- Installed the tools: uv 0.13.1, lk 3.0.1, gitleaks 8.30.1, Node 24.13.0, pnpm 12.29.0, Ollama 0.40.16, Docker 29.7.2, Claude Code 2.1.239.
- Moved to Claude Code in VS Code, with CLAUDE.md, the guide and the status file in the repo.

## In my own words

<!-- Write these yourself, with no AI. Two or three lines each. -->

- How a phone call reaches the agent:
- Why the LiveKit project uses the India region:
- Why Python comes from uv and not the Mac's python3:

## What broke and how I fixed it

- I pasted a command with a `#` comment into zsh and got an `if>` prompt, and nothing ran. zsh doesn't treat `#` as a comment at the prompt unless `setopt interactive_comments` is on, so the word `if` in the comment opened an if-block. Fix: Control+C, then run the commands without the comment.

## Questions I still have

-
