# Implementation Plan — `agent-eval-harness`

## Phase 1: Scaffold, Docs & Skills
- [x] Initialize standalone git repo and GitHub remote
- [x] Install project-local skills from `skills.sh`
- [x] Write `README.md`, `PLAN.md`, `STATE.md`, `AGENTS.md`

## Phase 2: Task Schema, Graders & 25 Messy Real-World Tasks
- [ ] Declarative task spec + isolated temp-workspace materializer
- [ ] Automated graders (`command_exit`, `stdout_regex`, `file_contains`, `file_not_contains`, `python_unittest`, `ast_check`, `forbidden_changes`)
- [ ] 25 distinct messy real-world coding/ops/debugging tasks with fixtures and deterministic tests

## Phase 3: Trajectory Runner, Failure Taxonomy & Replay Engine
- [ ] Subprocess / HTTP agent adapter runner logging every tool call, token count, latency, and failure mode to JSONL
- [ ] Deterministic trace replay engine (re-executes recorded tool actions against clean fixtures and re-grades)

## Phase 4: A/B Regression Diff & CLI
- [ ] Baseline vs variant diff engine catching silent regressions (`pass -> fail`), improvements (`fail -> pass`), token/latency deltas, and failure-mode shifts
- [ ] End-to-end tests across all 25 tasks, replay determinism, and A/B regression detection
