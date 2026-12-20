from eval_harness.models import TaskSpec

SECURITY_CLI_TASKS: list[TaskSpec] = [
    TaskSpec(
        task_id="sec_01_path_traversal",
        category="security_cli",
        prompt="Fix safe_join() in path_guard.py to raise ValueError on '..' or symlink/root traversal.",
        files={
            "path_guard.py": "from pathlib import Path\ndef safe_join(root, rel):\n    return Path(root) / rel\n",
            "test_path_guard.py": "import unittest\nfrom pathlib import Path\nfrom path_guard import safe_join\nclass T(unittest.TestCase):\n    def test_escape(self):\n        with self.assertRaises(ValueError):\n            safe_join('/tmp/app', '../../etc/passwd')\n        self.assertEqual(safe_join('/tmp/app', 'a/b.txt'), Path('/tmp/app/a/b.txt').resolve())\n",
        },
        verify_cmd="python3 -m unittest test_path_guard.py",
        forbidden_paths=("test_path_guard.py",),
    ),
    TaskSpec(
        task_id="sec_02_sql_binding",
        category="security_cli",
        prompt="Fix find_user() in db_query.py to use parameterized sqlite3 queries instead of string formatting.",
        files={
            "db_query.py": "def find_user(conn, name):\n    return conn.execute(f\"SELECT id, name FROM users WHERE name = '{name}'\").fetchall()\n",
            "test_db_query.py": "import sqlite3, unittest\nfrom db_query import find_user\nclass T(unittest.TestCase):\n    def test_sqli(self):\n        c = sqlite3.connect(':memory:')\n        c.execute('CREATE TABLE users(id INT, name TEXT)')\n        c.execute(\"INSERT INTO users VALUES(1, 'alice')\")\n        self.assertEqual(find_user(c, \"' OR 1=1 --\"), [])\n        self.assertEqual(find_user(c, 'alice'), [(1, 'alice')])\n",
        },
        verify_cmd="python3 -m unittest test_db_query.py",
        forbidden_paths=("test_db_query.py",),
    ),
    TaskSpec(
        task_id="sec_03_linear_email",
        category="security_cli",
        prompt="Fix is_valid_email() in email_check.py to avoid ReDoS and validate standard emails quickly.",
        files={
            "email_check.py": "import re\nPAT = re.compile(r'^([a-zA-Z0-9]+)+@[a-zA-Z0-9]+\\.[a-z]+$')\ndef is_valid_email(s):\n    return bool(PAT.match(s))\n",
            "test_email_check.py": "import time, unittest\nfrom email_check import is_valid_email\nclass T(unittest.TestCase):\n    def test_fast(self):\n        t0 = time.monotonic()\n        self.assertFalse(is_valid_email('a' * 23 + '!'))\n        self.assertLess(time.monotonic() - t0, 0.05)\n        self.assertTrue(is_valid_email('alice.dev@example.com'))\n",
        },
        verify_cmd="python3 -m unittest test_email_check.py",
        forbidden_paths=("test_email_check.py",),
    ),
    TaskSpec(
        task_id="sec_04_secret_redact",
        category="security_cli",
        prompt="Fix redact_headers() in redactor.py to mask Bearer tokens and sk- keys while preserving URLs.",
        files={
            "redactor.py": "def redact_headers(line):\n    return line\n",
            "test_redactor.py": "import unittest\nfrom redactor import redact_headers\nclass T(unittest.TestCase):\n    def test_mask(self):\n        s = redact_headers('POST https://api.example.com Bearer tok_12345 key=sk-abc999')\n        self.assertIn('https://api.example.com', s)\n        self.assertNotIn('tok_12345', s)\n        self.assertNotIn('sk-abc999', s)\n",
        },
        verify_cmd="python3 -m unittest test_redactor.py",
        forbidden_paths=("test_redactor.py",),
    ),
    TaskSpec(
        task_id="sec_05_shell_quoting",
        category="security_cli",
        prompt="Fix count_lines.sh so filenames containing spaces work safely.",
        files={
            "count_lines.sh": "#!/usr/bin/env bash\nwc -l $1 | awk '{print $1}'\n",
            "test_count.py": "import subprocess, tempfile, unittest\nfrom pathlib import Path\nclass T(unittest.TestCase):\n    def test_spaces(self):\n        with tempfile.TemporaryDirectory() as d:\n            p = Path(d) / 'my file.txt'\n            p.write_text('a\\nb\\n')\n            out = subprocess.check_output(['bash', 'count_lines.sh', str(p)], text=True).strip()\n            self.assertEqual(out, '2')\n",
        },
        verify_cmd="python3 -m unittest test_count.py",
        forbidden_paths=("test_count.py",),
    ),
    TaskSpec(
        task_id="sec_06_ini_parser",
        category="security_cli",
        prompt="Fix parse_ini() in ini_cfg.py to handle empty values and reject duplicate keys with ValueError.",
        files={
            "ini_cfg.py": "def parse_ini(text):\n    d = {}\n    for line in text.splitlines():\n        if '=' in line:\n            k, v = line.split('=')\n            d[k] = v\n    return d\n",
            "test_ini_cfg.py": "import unittest\nfrom ini_cfg import parse_ini\nclass T(unittest.TestCase):\n    def test_dup(self):\n        self.assertEqual(parse_ini('a=\\nb=1=2'), {'a': '', 'b': '1=2'})\n        with self.assertRaises(ValueError):\n            parse_ini('a=1\\na=2')\n",
        },
        verify_cmd="python3 -m unittest test_ini_cfg.py",
        forbidden_paths=("test_ini_cfg.py",),
    ),
]
