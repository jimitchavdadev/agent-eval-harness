# agent-eval-harness

An automated **eval, trace-replay, and A/B regression harness for AI coding agents** written in pure **Python 3.14** (stdlib).

## Why Python 3.14?
- Zero external dependency bloat; native `unittest`, `json`, `subprocess`, `difflib`, `ast`, and `statistics`.
- Direct JSONL trace serialization, deterministic replay engine, and side-by-side prompt/model A/B regression diffing.

## Core Capabilities
1. **25 Messy Real-World Tasks (`tasks/`)**:
   - Real debugging, refactoring, parser edge-cases, timezone/DST bugs, CSV/JSON corruption recovery, off-by-one pagination, SQL-injection parameterization, concurrency race fixes, shell script quoting fixes, dependency-free patching, etc.
   - Each task carries isolated fixture files, realistic messy instructions, constraints (forbidden paths/patterns), and deterministic automated graders (unit test runners, AST checks, output assertions, exit code checks).
2. **Full Trajectory & Telemetry Logger**:
   - Records every step: `turn`, `tool_name`, `tool_args`, `tool_output`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `status`, and classified `failure_mode` (`assertion_failed`, `tool_error`, `timeout`, `loop_detected`, `forbidden_edit`, `invalid_json`, `rate_limit`, `max_turns`).
3. **Deterministic Replay Engine**:
   - Replays saved JSONL trajectories in isolated temp copies of task fixtures without hitting live LLMs — letting you iterate on graders, verify determinism, and inspect exact step diffs.
4. **Prompt / Model A/B Regression Diff**:
   - Compares a baseline run vs a variant run (e.g. prompt v1 vs prompt v2, or model A vs model B) and outputs:
     - **Improved** (`fail -> pass`)
     - **Regressed / Silently Broke** (`pass -> fail`)
     - **Pass rate delta**, **p50/p95 latency delta**, **total token delta**, and **failure-mode shift table**.

## Quickstart
```bash
python3 -m unittest discover -s tests -v
python3 -m eval_harness.cli run --adapter builtin-baseline --out runs/baseline.jsonl
python3 -m eval_harness.cli compare --baseline runs/baseline.jsonl --variant runs/variant.jsonl
```

## Git Workflow
- Never commit directly to `main`.
- Implement phases on a feature branch, verify all 25 tasks + replay + A/B diff tests, then merge into `main`.
