# Hand-off: continue Daedalus from any Claude account

This folder lets anyone (or another Claude account) pick up the project without the original chat. Read in this order:

1. [CONTEXT.md](CONTEXT.md): what Daedalus is, every decision made so far, and the user's preferences.
2. [STATUS.md](STATUS.md): branches, what each workstream finished, what is open, things that cost money.
3. [RESUME_PROMPT.md](RESUME_PROMPT.md): a prompt to paste into a new Claude Code session to resume as the integrator.
4. [WORKSTREAMS.md](WORKSTREAMS.md): how to restart each parallel workstream.
5. [WAVE5_DYNAMIC_LEGS.md](WAVE5_DYNAMIC_LEGS.md): wave 5 (`humanoid_dynamic`, branch `wave5/dynamic-legs`) and its resume prompt.

Also in the repo: [docs/architecture.md](../docs/architecture.md) (the contract and ownership), [docs/import-and-corrections.md](../docs/import-and-corrections.md), and [docs/progress/](../docs/progress/) (one file per workstream; the workstream branches carry the newest versions).

Snapshot taken 2026-12-14 ~21:00 EST. Branch tips change as work continues: run `git fetch && git branch -r -v` for the current state.
