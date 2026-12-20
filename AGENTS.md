# AGENTS.md — `agent-eval-harness`

## Resume Protocol
When opening this repository in a new session:
1. Read `STATE.md` and `PLAN.md` immediately to resume from the exact checkpoint.
2. Check `git status` and `git branch -a`.

## Rules
- **Branching**: Never commit directly to `main`. Implement phases on a feature branch, test, then merge into `main`.
- **Self-Contained Isolation**: Everything lives inside this directory; do not import or reference sibling projects.
- **Size Cap**: Keep total directory size strictly under **1 GB** (`du -sh .`).
- **Eval Integrity**: All 25 tasks must have real fixtures and deterministic automated graders (no synthetic pass/fail shortcuts).

## Installed Local Skills (`.agents/skills/`)
- `agentic-eval`
- `eval-driven-dev`
- `metamorphic-testing`
- `python-testing-patterns`
- `e2e-testing-patterns`
- `technical-writing`
