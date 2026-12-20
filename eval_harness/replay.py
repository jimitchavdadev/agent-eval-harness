import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

from eval_harness.graders import grade_workspace, materialize_task
from eval_harness.tasks import task_by_id
from eval_harness.workspace_tools import execute_tool


@dataclass
class ReplayOutcome:
    task_id: str
    recorded_passed: bool
    replayed_passed: bool
    recorded_mode: str
    replayed_mode: str
    deterministic_match: bool


def replay_trace_file(trace_path: Path) -> list[ReplayOutcome]:
    outcomes: list[ReplayOutcome] = []
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        task = task_by_id(rec["task_id"])
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            forbidden = materialize_task(task, ws)
            for step in rec.get("steps", []):
                if step["tool"] != "__final__":
                    execute_tool(step["tool"], step.get("args", {}), ws)
            mode_hint = rec["failure_mode"] if rec["failure_mode"] in (
                "timeout", "loop_detected", "invalid_json", "rate_limit", "max_turns"
            ) else "none"
            replayed_ok, replayed_mode, _ = grade_workspace(task, ws, forbidden, agent_error_mode=mode_hint)

        rec_ok = bool(rec["passed"])
        rec_mode = str(rec["failure_mode"])
        outcomes.append(
            ReplayOutcome(
                task_id=task.task_id,
                recorded_passed=rec_ok,
                replayed_passed=replayed_ok,
                recorded_mode=rec_mode,
                replayed_mode=replayed_mode,
                deterministic_match=(rec_ok == replayed_ok and rec_mode == replayed_mode),
            )
        )
    return outcomes
