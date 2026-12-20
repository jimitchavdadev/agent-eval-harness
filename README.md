# agent-eval-harness

`agent-eval-harness` is an offline-capable evaluation, deterministic trace replay, and A/B regression comparison harness for coding agents, written in Python 3 standard library. It packages 25 real-world bug-fixing and security tasks with isolated fixtures, records per-step tool and token telemetry to JSONL, replays saved trajectories without live LLM calls, and diffs baseline versus variant runs.

Read [ARCHITECTURE.md](ARCHITECTURE.md) for the task catalog structure, grading isolation, failure taxonomy, and replay guarantees.

## Purpose and scope

Unit tests verify static functions; agent evaluations must test multi-turn tool execution against messy file state, track token and latency budgets, and catch silent regressions where a prompt or model change fixes three tasks while breaking a previously passing one.

This harness separates task definitions, execution adapters, deterministic graders, replay, and A/B diffing. It includes built-in scripted baseline/variant adapters for offline testing and an OpenAI-compatible HTTP adapter for live models.

## Quickstart

Requirements: Python 3.12+ (tested on Python 3.14.10).

```bash
python3 -m unittest discover -s tests -v
python3 -m eval_harness.cli list-tasks
python3 -m eval_harness.cli run --adapter baseline --out /tmp/base.jsonl
python3 -m eval_harness.cli run --adapter variant --out /tmp/var.jsonl
python3 -m eval_harness.cli replay --trace /tmp/base.jsonl
python3 -m eval_harness.cli compare --baseline /tmp/base.jsonl --variant /tmp/var.jsonl
```

## CLI reference

| Subcommand | Flags | Description |
|---|---|---|
| `list-tasks` | none | Print all 25 task IDs, categories, and prompts |
| `run` | `--adapter {baseline,variant,http}`, `--out`, `--base-url`, `--model`, `--api-key`, `--system-prompt` | Execute all 25 tasks in fresh temp workspaces and write JSONL traces |
| `replay` | `--trace` | Re-run recorded tool actions from a JSONL file against clean fixtures and verify grader determinism |
| `compare` | `--baseline`, `--variant` | Diff pass rate, improved tasks, regressed tasks, token delta, p95 latency delta, and failure modes |

## Verification and sample A/B run

Run the full test suite:

```bash
python3 -m unittest discover -s tests -v
```

All 4 integration tests pass in `21.6 s`, confirming that all 25 tasks have unique IDs and genuinely fail before modification, forbidden test-file edits trigger `forbidden_edit`, JSONL replay matches original outcomes `25/25`, and the HTTP adapter runs live multi-turn tool calls.

Running the built-in baseline versus variant comparison on the 25-task suite produced:

- Baseline pass: `12/25` (`48.0%`, `13` `assertion_failed`)
- Variant pass: `15/25` (`60.0%`, `10` `assertion_failed`)
- Improved (`fail -> pass`): `conc_02_atomic_counter`, `data_05_semver_sort`, `py_04_money_cents`, `sec_04_secret_redact`
- Regressed (`pass -> fail`): `sec_05_shell_quoting`
- Token delta: `+1205`, p95 latency delta: `+0.04 ms`
- Replay determinism: `25/25` exact matches
