import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from eval_harness.adapters import baseline_adapter, make_http_adapter, variant_adapter
from eval_harness.compare import compare_runs, format_compare_report
from eval_harness.graders import grade_workspace, materialize_task
from eval_harness.replay import replay_trace_file
from eval_harness.runner import run_eval_suite
from eval_harness.tasks import load_all_tasks


class TestEvalHarnessE2E(unittest.TestCase):
    def test_all_25_tasks_unique_and_initially_failing(self) -> None:
        tasks = load_all_tasks()
        self.assertEqual(len(tasks), 25)
        self.assertEqual(len({t.task_id for t in tasks}), 25)
        # Every task must genuinely fail before any agent edits it
        for t in tasks:
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp)
                hashes = materialize_task(t, ws)
                passed, mode, _ = grade_workspace(t, ws, hashes)
                self.assertFalse(passed, f"{t.task_id} unexpectedly passed without fix")
                self.assertEqual(mode, "assertion_failed")

    def test_forbidden_edit_detected(self) -> None:
        t = load_all_tasks()[0]
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            hashes = materialize_task(t, ws)
            (ws / t.forbidden_paths[0]).write_text("# tampered\n", encoding="utf-8")
            passed, mode, _ = grade_workspace(t, ws, hashes)
            self.assertFalse(passed)
            self.assertEqual(mode, "forbidden_edit")

    def test_e2e_run_replay_and_ab_compare_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            base_jsonl = d / "baseline.jsonl"
            var_jsonl = d / "variant.jsonl"
            tasks = load_all_tasks()

            base_res = run_eval_suite(tasks, baseline_adapter, "baseline", base_jsonl)
            var_res = run_eval_suite(tasks, variant_adapter, "variant", var_jsonl)
            self.assertEqual(len(base_res), 25)
            self.assertEqual(len(var_res), 25)

            outcomes = replay_trace_file(base_jsonl)
            self.assertEqual(len(outcomes), 25)
            self.assertTrue(all(o.deterministic_match for o in outcomes))

            rep = compare_runs(base_jsonl, var_jsonl)
            self.assertEqual(rep.baseline_pass, 12)
            self.assertEqual(rep.variant_pass, 15)
            self.assertIn("py_04_money_cents", rep.improved)
            self.assertIn("sec_05_shell_quoting", rep.regressed)
            text = format_compare_report(rep)
            self.assertIn("Silently Broke / Regressed (1)", text)

            # Exercise CLI subcommands end-to-end
            out = subprocess.check_output(
                [sys.executable, "-m", "eval_harness.cli", "compare", "--baseline", str(base_jsonl), "--variant", str(var_jsonl)],
                text=True,
            )
            self.assertIn("sec_05_shell_quoting", out)

    def test_http_adapter_runs_real_http_loop(self) -> None:
        t = load_all_tasks()[0]

        class Handler(BaseHTTPRequestHandler):
            step = 0
            def do_POST(self):
                Handler.step += 1
                _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                if Handler.step == 1:
                    msg = {"role": "assistant", "tool_calls": [{"id": "1", "type": "function", "function": {
                        "name": "edit_file", "arguments": json.dumps({"path": "pager.py", "target": "start = page * size", "replacement": "start = (max(1, page) - 1) * size"})
                    }}]}
                else:
                    msg = {"role": "assistant", "content": "Fixed"}
                raw = json.dumps({"usage": {"prompt_tokens": 50, "completion_tokens": 10}, "choices": [{"message": msg}]}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
            def log_message(self, *a):
                return

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            url = f"http://127.0.0.1:{srv.server_address[1]}/v1"
            res = run_eval_suite([t], make_http_adapter(url, "test-model"), "http-test")
            self.assertTrue(res[0].passed)
            self.assertEqual(res[0].prompt_tokens, 100)
        finally:
            srv.shutdown(); srv.server_close()
