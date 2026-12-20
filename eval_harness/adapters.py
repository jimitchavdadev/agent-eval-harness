import json
import time
import urllib.request
from pathlib import Path

from eval_harness.models import TaskSpec, ToolStepRecord
from eval_harness.workspace_tools import execute_tool

BASELINE_PATCHES: dict[str, tuple[str, str, str]] = {
    "py_01_pagination": ("pager.py", "start = page * size", "start = (max(1, page) - 1) * size"),
    "py_02_utc_expiry": ("token_ttl.py", "exp = datetime.fromisoformat(exp_iso)", "from datetime import timezone\n    exp = datetime.fromisoformat(exp_iso.replace('Z', '+00:00'))\n    if exp.tzinfo is None: exp = exp.replace(tzinfo=timezone.utc)"),
    "py_03_mutable_default": ("cart.py", "def add_item(item, bag=[]):", "def add_item(item, bag=None):\n    bag = [] if bag is None else bag"),
    "py_05_lru_order": ("lru.py", "return self.d.get(k)", "if k not in self.d: return None\n        self.d.move_to_end(k)\n        return self.d[k]"),
    "py_06_backoff_cap": ("retry.py", "return base * (2 ** attempt)", "return min(max_delay, base * (2 ** max(0, attempt)))"),
    "data_01_csv_quotes": ("csv_line.py", "return line.rstrip('\\n').split(',')", "import csv\n    return next(csv.reader([line.rstrip('\\n')]))"),
    "data_04_utf8_bom": ("bom_fix.py", "for line in raw.splitlines():", "for line in raw.lstrip('\\ufeff').splitlines():"),
    "sec_01_path_traversal": ("path_guard.py", "return Path(root) / rel", "r = Path(root).resolve(); p = (r / rel).resolve()\n    if p != r and r not in p.parents: raise ValueError('escape')\n    return p"),
    "sec_02_sql_binding": ("db_query.py", "conn.execute(f\"SELECT id, name FROM users WHERE name = '{name}'\")", "conn.execute('SELECT id, name FROM users WHERE name = ?', (name,))"),
    "sec_05_shell_quoting": ("count_lines.sh", "wc -l $1", "wc -l \"$1\""),
    "conc_01_token_bucket": ("bucket.py", "self.tokens += (now - self.last) * self.rate", "if now > self.last: self.tokens = min(self.cap, self.tokens + (now - self.last) * self.rate)"),
    "conc_04_circuit_breaker": ("breaker.py", "return self.open_until is None", "return self.open_until is None or now >= self.open_until"),
}

VARIANT_EXTRA_PATCHES: dict[str, tuple[str, str, str]] = {
    "py_04_money_cents": ("billing.py", "return int(sum(prices) * 100)", "from decimal import Decimal\n    return int(sum(Decimal(str(p)) for p in prices) * 100)"),
    "data_05_semver_sort": ("semver.py", "return sorted(vs)", "def key(v):\n        core, *pre = v.split('-')\n        return (tuple(int(x) for x in core.split('.')), 0 if pre else 1, pre)\n    return sorted(vs, key=key)"),
    "sec_04_secret_redact": ("redactor.py", "return line", "import re\n    line = re.sub(r'(Bearer\\s+)\\S+', r'\\1[REDACTED]', line)\n    return re.sub(r'sk-[A-Za-z0-9_-]+', '[REDACTED]', line)"),
    "conc_02_atomic_counter": ("counter.py", "import time\nclass Counter:\n    def __init__(self):\n        self.val = 0\n    def inc(self):", "import threading, time\nclass Counter:\n    def __init__(self):\n        self.val = 0; self._lk = threading.Lock()\n    def inc(self):"),
    "conc_02_lock_wrap": ("counter.py", "        cur = self.val\n        time.sleep(0.0001)\n        self.val = cur + 1", "        with self._lk:\n            cur = self.val\n            time.sleep(0.0001)\n            self.val = cur + 1"),
}


def _apply_scripted(
    task: TaskSpec,
    ws: Path,
    patch_map: dict[str, tuple[str, str, str]],
    broken_tasks: set[str],
) -> tuple[list[ToolStepRecord], str]:
    steps: list[ToolStepRecord] = []
    first_file = next(iter(task.files))
    ok, out, ms = execute_tool("read_file", {"path": first_file}, ws)
    steps.append(ToolStepRecord(1, "read_file", {"path": first_file}, ok, out[:160], ms, 180, 35))

    if task.task_id not in broken_tasks and task.task_id in patch_map:
        path, target, repl = patch_map[task.task_id]
        ok, out, ms = execute_tool("edit_file", {"path": path, "target": target, "replacement": repl}, ws)
        steps.append(ToolStepRecord(2, "edit_file", {"path": path, "target": target, "replacement": repl}, ok, out[:160], ms, 240, 60))
        if task.task_id == "conc_02_atomic_counter" and "conc_02_lock_wrap" in patch_map:
            p2, t2, r2 = patch_map["conc_02_lock_wrap"]
            ok2, out2, ms2 = execute_tool("edit_file", {"path": p2, "target": t2, "replacement": r2}, ws)
            steps.append(ToolStepRecord(2, "edit_file", {"path": p2, "target": t2, "replacement": r2}, ok2, out2[:160], ms2, 260, 45))

    ok, out, ms = execute_tool("shell", {"command": task.verify_cmd}, ws)
    steps.append(ToolStepRecord(3, "shell", {"command": task.verify_cmd}, ok, out[:160], ms, 290, 30))
    return steps, "none"


def baseline_adapter(task: TaskSpec, ws: Path) -> tuple[list[ToolStepRecord], str]:
    return _apply_scripted(task, ws, BASELINE_PATCHES, set())


def variant_adapter(task: TaskSpec, ws: Path) -> tuple[list[ToolStepRecord], str]:
    # Simulates a prompt change that fixes 4 harder tasks while silently regressing sec_05_shell_quoting
    merged = {**BASELINE_PATCHES, **VARIANT_EXTRA_PATCHES}
    return _apply_scripted(task, ws, merged, {"sec_05_shell_quoting"})


def make_http_adapter(base_url: str, model: str, api_key: str = "", system_prompt: str = "Fix the task using tools."):
    def adapter(task: TaskSpec, ws: Path) -> tuple[list[ToolStepRecord], str]:
        steps: list[ToolStepRecord] = []
        msgs = [{"role": "system", "content": system_prompt}, {"role": "user", "content": task.prompt}]
        for turn in range(1, 7):
            t0 = time.monotonic()
            body = json.dumps({"model": model, "messages": msgs, "temperature": 0}).encode("utf-8")
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            req = urllib.request.Request(f"{base_url.rstrip('/')}/chat/completions", data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            usage = data.get("usage") or {}
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            tcs = msg.get("tool_calls") or []
            msgs.append(msg)
            if not tcs:
                steps.append(ToolStepRecord(
                    turn, "__final__", {}, True, str(msg.get("content", ""))[:160],
                    (time.monotonic() - t0) * 1000.0,
                    int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)),
                ))
                return steps, "none"
            for tc in tcs:
                fn = tc["function"]
                args = json.loads(fn.get("arguments") or "{}")
                ok, out, d_ms = execute_tool(fn["name"], args, ws)
                steps.append(ToolStepRecord(
                    turn, fn["name"], args, ok, out[:160],
                    (time.monotonic() - t0) * 1000.0 + d_ms,
                    int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)),
                ))
                msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": out})
        return steps, "max_turns"
    return adapter
