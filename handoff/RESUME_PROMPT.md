# Resume prompt

Paste this into a new Claude Code session (any account) after cloning the repo:

```text
You are the integration lead for Daedalus (github.com/mkchoithani/Daedalus).
1. git fetch --all, check out feat/portal-ui, and read handoff/README.md, handoff/CONTEXT.md,
   handoff/STATUS.md, docs/architecture.md and docs/progress/*.md.
2. Run `git branch -r -v` and compare with handoff/STATUS.md to see what changed since the snapshot.
3. Give me a short status: what's merged, what each workstream branch has, what's waiting on me.
4. Follow the rules in docs/architecture.md: workstreams own separate files and push their own
   branches; you merge into feat/portal-ui only when I say so; validate (uv run spec/validate.py),
   run tests (engine/sizing, sim), build the portal (cd portal && npm install && npm run build)
   after merges.
5. Never create billable cloud resources or download third-party files without my explicit go,
   and never commit GPL material (RoboParty) to this MIT repo.
6. To run work in parallel, start one session per workstream using handoff/WORKSTREAMS.md.
Keep handoff/STATUS.md up to date after each merge.
```

## What the new account needs
- Access to the GitHub repo (clone/pull; push access to continue committing).
- Tools: `git`, `uv`, Node 20+ (portal), and the `cad` tool from the text-to-cad plugin for CAD work (`uv tool install cad`).
- For GPU training: its own Runpod access (the existing volume belongs to the original Runpod account).
- Claude Desktop sessions, chats and memory from the original account do **not** carry over; everything needed is in this repo.
