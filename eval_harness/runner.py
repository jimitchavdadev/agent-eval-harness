import json
import tempfile
import time
from pathlib import Path
from typing import Callable

from eval_harness.graders import grade_workspace, materialize_task
from eval_harness.models import TaskRunResult, TaskSpec, ToolStepRecord

AdapterFn = Callable[[TaskSpec, Path], tuple[list[ToolStepRecord], str]]


def run_eval_suite(
    tasks: list[TaskSpec],
    adapter: AdapterFn,
    run_label: str,
    out_jsonl: Path | None = None,
) -> list[TaskRunResult]:
    results: list[TaskRunResult] = []
    if out_jsonl is not None:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")

    for task in tasks:
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            forbidden_hashes = materialize_task(task, ws)
            steps, agent_mode = adapter(task, ws)
            passed, failure_mode, grader_out = grade_workspace(
                task, ws, forbidden_hashes, agent_error_mode=agent_mode
            )

        latency_ms = (time.monotonic() - t0) * 1000.0
        turns = max((s.turn for s in steps), default=0)
        p_tok = sum(s.prompt_tokens for s in steps)
        c_tok = sum(s.completion_tokens for s in steps)
        res = TaskRunResult(
            task_id=task.task_id,
            run_label=run_label,
            passed=passed,
            failure_mode=failure_mode,
            turns=turns,
            tool_calls=len(steps),
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            latency_ms=latency_ms,
            grader_output=grader_out,
            steps=steps,
        )
        results.append(res)
        if out_jsonl is not None:
            with out_jsonl.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(res.to_dict()) + "\n")

    return results
