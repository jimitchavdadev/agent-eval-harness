from dataclasses import dataclass, field
from typing import Any

FAILURE_MODES = (
    "none",
    "assertion_failed",
    "tool_error",
    "timeout",
    "loop_detected",
    "forbidden_edit",
    "invalid_json",
    "rate_limit",
    "max_turns",
)


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    category: str
    prompt: str
    files: dict[str, str]
    verify_cmd: str
    forbidden_paths: tuple[str, ...] = ()
    timeout_sec: int = 10


@dataclass
class ToolStepRecord:
    turn: int
    tool: str
    args: dict[str, Any]
    ok: bool
    output_preview: str
    duration_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class TaskRunResult:
    task_id: str
    run_label: str
    passed: bool
    failure_mode: str
    turns: int
    tool_calls: int
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    grader_output: str
    steps: list[ToolStepRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "run_label": self.run_label,
            "passed": self.passed,
            "failure_mode": self.failure_mode,
            "turns": self.turns,
            "tool_calls": self.tool_calls,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "latency_ms": round(self.latency_ms, 2),
            "grader_output": self.grader_output,
            "steps": [
                {
                    "turn": s.turn,
                    "tool": s.tool,
                    "args": s.args,
                    "ok": s.ok,
                    "output_preview": s.output_preview,
                    "duration_ms": round(s.duration_ms, 2),
                    "prompt_tokens": s.prompt_tokens,
                    "completion_tokens": s.completion_tokens,
                }
                for s in self.steps
            ],
        }
