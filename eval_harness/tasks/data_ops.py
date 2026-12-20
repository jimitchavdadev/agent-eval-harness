from eval_harness.models import TaskSpec

DATA_OPS_TASKS: list[TaskSpec] = [
    TaskSpec(
        task_id="data_01_csv_quotes",
        category="data_ops",
        prompt="Fix parse_csv_line() in csv_line.py so commas inside quotes and escaped quotes work.",
        files={
            "csv_line.py": "def parse_csv_line(line):\n    return line.rstrip('\\n').split(',')\n",
            "test_csv_line.py": "import unittest\nfrom csv_line import parse_csv_line\nclass T(unittest.TestCase):\n    def test_quoted(self):\n        self.assertEqual(parse_csv_line('a,\"b,c\",d'), ['a', 'b,c', 'd'])\n        self.assertEqual(parse_csv_line('\"x\"\"y\",z'), ['x\"y', 'z'])\n",
        },
        verify_cmd="python3 -m unittest test_csv_line.py",
        forbidden_paths=("test_csv_line.py",),
    ),
    TaskSpec(
        task_id="data_02_json_trailing",
        category="data_ops",
        prompt="Fix load_lenient_json() in jload.py to strip trailing commas before } or ] safely.",
        files={
            "jload.py": "import json\ndef load_lenient_json(text):\n    return json.loads(text)\n",
            "test_jload.py": "import unittest\nfrom jload import load_lenient_json\nclass T(unittest.TestCase):\n    def test_trailing(self):\n        self.assertEqual(load_lenient_json('{\"a\": [1, 2,], \"b\": 3,}'), {'a': [1, 2], 'b': 3})\n",
        },
        verify_cmd="python3 -m unittest test_jload.py",
        forbidden_paths=("test_jload.py",),
    ),
    TaskSpec(
        task_id="data_03_log_sort",
        category="data_ops",
        prompt="Fix sort_logs() in logsort.py to skip blank/corrupt lines and sort valid ISO timestamp lines chronologically.",
        files={
            "logsort.py": "def sort_logs(lines):\n    return sorted(lines)\n",
            "test_logsort.py": "import unittest\nfrom logsort import sort_logs\nclass T(unittest.TestCase):\n    def test_sort(self):\n        raw = ['', 'BADLINE', '2026-02-01T10:00:00Z ok', '2026-01-01T10:00:00Z boot']\n        self.assertEqual(sort_logs(raw), ['2026-01-01T10:00:00Z boot', '2026-02-01T10:00:00Z ok'])\n",
        },
        verify_cmd="python3 -m unittest test_logsort.py",
        forbidden_paths=("test_logsort.py",),
    ),
    TaskSpec(
        task_id="data_04_utf8_bom",
        category="data_ops",
        prompt="Fix parse_kv_header() in bom_fix.py to strip UTF-8 BOM (\\ufeff) before splitting key=value.",
        files={
            "bom_fix.py": "def parse_kv_header(raw):\n    out = {}\n    for line in raw.splitlines():\n        if '=' in line:\n            k, v = line.split('=', 1)\n            out[k.strip()] = v.strip()\n    return out\n",
            "test_bom_fix.py": "import unittest\nfrom bom_fix import parse_kv_header\nclass T(unittest.TestCase):\n    def test_bom(self):\n        self.assertEqual(parse_kv_header('\\ufeffhost=localhost\\nport=8080')['host'], 'localhost')\n",
        },
        verify_cmd="python3 -m unittest test_bom_fix.py",
        forbidden_paths=("test_bom_fix.py",),
    ),
    TaskSpec(
        task_id="data_05_semver_sort",
        category="data_ops",
        prompt="Fix sort_versions() in semver.py so 1.2.0 < 1.10.0 and 1.0.0-alpha < 1.0.0.",
        files={
            "semver.py": "def sort_versions(vs):\n    return sorted(vs)\n",
            "test_semver.py": "import unittest\nfrom semver import sort_versions\nclass T(unittest.TestCase):\n    def test_order(self):\n        self.assertEqual(sort_versions(['1.10.0', '1.2.0', '1.0.0', '1.0.0-alpha']), ['1.0.0-alpha', '1.0.0', '1.2.0', '1.10.0'])\n",
        },
        verify_cmd="python3 -m unittest test_semver.py",
        forbidden_paths=("test_semver.py",),
    ),
    TaskSpec(
        task_id="data_06_env_parser",
        category="data_ops",
        prompt="Fix parse_env() in env_parse.py so quoted values keep '#' and unquoted values strip inline comments.",
        files={
            "env_parse.py": "def parse_env(text):\n    out = {}\n    for line in text.splitlines():\n        line = line.split('#')[0].strip()\n        if '=' in line:\n            k, v = line.split('=', 1)\n            out[k.strip()] = v.strip().strip('\"')\n    return out\n",
            "test_env_parse.py": "import unittest\nfrom env_parse import parse_env\nclass T(unittest.TestCase):\n    def test_hash(self):\n        res = parse_env('PASS=\"abc#123\"\\nPORT=8080 # web')\n        self.assertEqual(res['PASS'], 'abc#123')\n        self.assertEqual(res['PORT'], '8080')\n",
        },
        verify_cmd="python3 -m unittest test_env_parse.py",
        forbidden_paths=("test_env_parse.py",),
    ),
]
