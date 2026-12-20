# System architecture

`agent-eval-harness` treats each evaluation task as an isolated fixture dictionary paired with an immutable verification command and forbidden-path digest list.

## Evaluation, replay, and diff pipeline

```
TaskSpec (files, verify_cmd, forbidden_paths)
   |
   +--> materialize_task(task, tmpdir) ---> SHA-256 snapshot of forbidden_paths
   |
   +--> AdapterFn(task, tmpdir) ----------> ToolStepRecord[] + agent_error_mode
   |       (scripted baseline/variant, or live HTTP /chat/completions)
   |
   +--> grade_workspace(task, tmpdir, forbidden_hashes, agent_error_mode)
   |       |-- checks forbidden_paths SHA-256 parity ("forbidden_edit")
   |       |-- checks agent termination mode (timeout / loop_detected / rate_limit / max_turns)
   |       +-- runs verify_cmd via subprocess with timeout ("none" or "assertion_failed")
   |
   +--> JSONL trace file (one TaskRunResult JSON line per task)
           |
           +--> replay_trace_file(): re-materializes fixtures -> replays tool args -> re-grades
           +--> compare_runs(baseline, variant): computes improved, regressed, token & p95 deltas
```

## Code architecture

| File | Responsibility | Key symbols |
|---|---|---|
| `eval_harness/models.py` | Task, step, run result schemas and `FAILURE_MODES` tuple | `TaskSpec`, `ToolStepRecord`, `TaskRunResult` |
| `eval_harness/tasks/__init__.py` | Aggregates all 25 tasks and provides ID lookup | `load_all_tasks`, `task_by_id` |
| `eval_harness/tasks/python_bugs.py` | 7 Python logic, TZ, float, LRU, backoff, merge bugs | `PYTHON_BUG_TASKS` |
| `eval_harness/tasks/data_ops.py` | 6 CSV, JSON, log sort, UTF-8 BOM, semver, `.env` tasks | `DATA_OPS_TASKS` |
| `eval_harness/tasks/security_cli.py` | 6 path traversal, SQLi, ReDoS, redaction, shell quoting, INI tasks | `SECURITY_CLI_TASKS` |
| `eval_harness/tasks/concurrency_edge.py` | 6 token bucket, race, ring buffer, breaker, TTL, deadlock tasks | `CONCURRENCY_EDGE_TASKS` |
| `eval_harness/workspace_tools.py` | Workspace-confined `read_file`, `write_file`, `edit_file`, `shell` | `execute_tool` |
| `eval_harness/graders.py` | Fixture materializer, tamper check, subprocess grader | `materialize_task`, `grade_workspace` |
| `eval_harness/runner.py` | Runs task list through an adapter and writes JSONL output | `run_eval_suite` |
| `eval_harness/replay.py` | Re-executes recorded tool steps without contacting an LLM | `replay_trace_file`, `ReplayOutcome` |
| `eval_harness/compare.py` | Computes pass deltas, regressions, failure shifts, p95 delta | `compare_runs`, `CompareReport` |
| `eval_harness/adapters.py` | Scripted baseline/variant adapters and live HTTP adapter | `baseline_adapter`, `variant_adapter`, `make_http_adapter` |
| `eval_harness/cli.py` | Subcommand entrypoint | `main` |

## Failure taxonomy

`FAILURE_MODES` classifies every non-passing task into one of eight explicit buckets rather than a generic boolean failure:

- `assertion_failed`: agent finished normally, `verify_cmd` exited non-zero.
- `forbidden_edit`: SHA-256 digest of a protected test file changed during the run.
- `tool_error`: adapter reported a tool execution fault before failing grading.
- `timeout`: either the agent or `verify_cmd` exceeded its wall-clock deadline.
- `loop_detected`, `invalid_json`, `rate_limit`, `max_turns`: agent-side termination causes propagated by `grade_workspace`.

## Design choices and known limits

- **Temp-directory isolation per task**: Every task materializes into a fresh `tempfile.TemporaryDirectory()` for both live runs and replays, preventing cross-task state leakage at the cost of small filesystem churn per task.
- **Deterministic replay assumptions**: `replay_trace_file` skips `__final__` summary steps and re-executes recorded file and shell mutations in order. Tasks whose outcomes depend on wall-clock timestamps or external network state would diverge during replay; the current 25-task suite avoids external state for this reason.
- **Grader scope**: Grading relies on exit codes and SHA-256 tamper checks rather than LLM-as-a-judge scoring, keeping evals fast and reproducible on deterministic coding tasks.
