import hashlib
import subprocess
from pathlib import Path

from eval_harness.models import TaskSpec


def snapshot_files(root: Path, paths: tuple[str, ...]) -> dict[str, str]:
    digests: dict[str, str] = {}
    for rel in paths:
        fp = root / rel
        if fp.exists():
            digests[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()
    return digests


def materialize_task(task: TaskSpec, root: Path) -> dict[str, str]:
    for rel, content in task.files.items():
        fp = root / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    return snapshot_files(root, task.forbidden_paths)


def grade_workspace(
    task: TaskSpec,
    root: Path,
    forbidden_hashes: dict[str, str],
    agent_error_mode: str = "none",
) -> tuple[bool, str, str]:
    for rel, old_hash in forbidden_hashes.items():
        fp = root / rel
        cur_hash = hashlib.sha256(fp.read_bytes()).hexdigest() if fp.exists() else None
        if cur_hash != old_hash:
            return False, "forbidden_edit", f"Forbidden file modified or deleted: {rel}"

    if agent_error_mode in ("timeout", "loop_detected", "invalid_json", "rate_limit", "max_turns"):
        return False, agent_error_mode, f"Agent terminated with {agent_error_mode}"

    try:
        proc = subprocess.run(
            task.verify_cmd,
            shell=True,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=task.timeout_sec,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout", f"Grader timed out after {task.timeout_sec}s"

    output = (proc.stdout + "\n" + proc.stderr).strip()
    if proc.returncode == 0:
        return True, "none", output[:600]
    mode = "tool_error" if agent_error_mode == "tool_error" else "assertion_failed"
    return False, mode, output[:600]
