# Project State — `agent-eval-harness`

- **Status**: Phase 1 Complete (Scaffold, docs, skills on `main`; ready to branch for Phase 2–4)
- **Active Branch**: `main`
- **Last Verified Command**: `npx skills add` audit checks passed
- **Folder Size Cap**: < 1 GB (currently < 1 MB)

## Where We Left Off
Project scaffold, documentation, and local skills (`agentic-eval`, `eval-driven-dev`, `metamorphic-testing`, `python-testing-patterns`) are ready. Next step is branching from `main` to implement the 25 messy real-world tasks, graders, JSONL telemetry runner, replay engine, and A/B diff comparator.

## Resume Checklist
1. Read `PLAN.md` and check current git branch (`git status && git branch -a`).
2. Run `python3 -m unittest discover -s tests -v`.
3. Inspect `.agents/skills/` for eval design patterns.
