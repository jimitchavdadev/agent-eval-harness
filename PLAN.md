# Implementation Plan — `agent-eval-harness`

## Phase 1: Scaffold, Docs & Skills
- [x] Initialize standalone git repo and GitHub remote
- [x] Install project-local skills from `skills.sh` (including `e2e-testing-patterns`)
- [x] Write `README.md`, `PLAN.md`, `STATE.md`, `AGENTS.md`

## Phase 2: Task Schema, Graders & 25 Messy Real-World Tasks
- [x] Declarative task spec + isolated temp-workspace materializer (`eval_harness/models.py`, `eval_harness/graders.py`)
- [x] Automated graders (`verify_cmd`, `forbidden_edit` SHA-256 tamper detection, timeout/failure-mode classification)
- [x] 25 distinct messy real-world tasks across 4 categories (`python_bugs`, `data_ops`, `security_cli`, `concurrency_edge`)

## Phase 3: Trajectory Runner, Failure Taxonomy & Replay Engine
- [x] JSONL trajectory runner logging every tool call, token count, latency, and failure mode (`eval_harness/runner.py`)
- [x] Deterministic trace replay engine re-materializing fixtures and re-grading without LLM calls (`eval_harness/replay.py`)

## Phase 4: A/B Regression Diff & CLI
- [x] Baseline vs variant diff engine catching improvements (`fail -> pass`), silent regressions (`pass -> fail`), token/p95 latency deltas, and failure-mode shifts (`eval_harness/compare.py`)
- [x] CLI (`list-tasks`, `run`, `replay`, `compare`) + E2E tests across all 25 tasks and live HTTP adapter (`tests/test_harness.py`)
