import subprocess
import time
from pathlib import Path
from typing import Any


def execute_tool(tool: str, args: dict[str, Any], root: Path) -> tuple[bool, str, float]:
    t0 = time.monotonic()
    root_resolved = root.resolve()
    try:
        if tool == "read_file":
            rel = str(args.get("path", ""))
            fp = (root_resolved / rel).resolve()
            if root_resolved not in fp.parents and fp != root_resolved:
                return False, f"path escapes root: {rel}", (time.monotonic() - t0) * 1000.0
            if not fp.is_file():
                return False, f"file not found: {rel}", (time.monotonic() - t0) * 1000.0
            return True, fp.read_text(encoding="utf-8"), (time.monotonic() - t0) * 1000.0

        if tool == "write_file":
            rel = str(args.get("path", ""))
            fp = (root_resolved / rel).resolve()
            if root_resolved not in fp.parents:
                return False, f"path escapes root: {rel}", (time.monotonic() - t0) * 1000.0
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(str(args.get("content", "")), encoding="utf-8")
            return True, f"wrote {rel}", (time.monotonic() - t0) * 1000.0

        if tool == "edit_file":
            rel = str(args.get("path", ""))
            fp = (root_resolved / rel).resolve()
            if root_resolved not in fp.parents or not fp.is_file():
                return False, f"invalid edit target: {rel}", (time.monotonic() - t0) * 1000.0
            target = str(args.get("target", ""))
            repl = str(args.get("replacement", ""))
            text = fp.read_text(encoding="utf-8")
            if target not in text:
                return False, f"target not found in {rel}", (time.monotonic() - t0) * 1000.0
            fp.write_text(text.replace(target, repl, 1), encoding="utf-8")
            return True, f"edited {rel}", (time.monotonic() - t0) * 1000.0

        if tool == "shell":
            cmd = str(args.get("command", ""))
            proc = subprocess.run(cmd, shell=True, cwd=str(root_resolved), capture_output=True, text=True, timeout=10)
            out = (proc.stdout + "\n" + proc.stderr).strip()
            return proc.returncode == 0, f"exit={proc.returncode}\n{out[:500]}", (time.monotonic() - t0) * 1000.0

        return False, f"unknown tool: {tool}", (time.monotonic() - t0) * 1000.0
    except Exception as exc:
        return False, f"tool exception: {exc}", (time.monotonic() - t0) * 1000.0
