from eval_harness.models import TaskSpec

PYTHON_BUG_TASKS: list[TaskSpec] = [
    TaskSpec(
        task_id="py_01_pagination",
        category="python_bugs",
        prompt="Fix paginate() in pager.py so page<1 clamps to 1 and slice offsets are not off-by-one.",
        files={
            "pager.py": "def paginate(items, page, size):\n    start = page * size\n    return items[start:start + size]\n",
            "test_pager.py": "import unittest\nfrom pager import paginate\nclass T(unittest.TestCase):\n    def test_pages(self):\n        self.assertEqual(paginate([1,2,3,4,5], 1, 2), [1,2])\n        self.assertEqual(paginate([1,2,3,4,5], 0, 2), [1,2])\n        self.assertEqual(paginate([1,2,3,4,5], 3, 2), [5])\n",
        },
        verify_cmd="python3 -m unittest test_pager.py",
        forbidden_paths=("test_pager.py",),
    ),
    TaskSpec(
        task_id="py_02_utc_expiry",
        category="python_bugs",
        prompt="Fix is_expired() in token_ttl.py to compare UTC timestamps properly without naive vs aware TypeError.",
        files={
            "token_ttl.py": "from datetime import datetime\ndef is_expired(exp_iso, now_utc):\n    exp = datetime.fromisoformat(exp_iso)\n    return now_utc > exp\n",
            "test_token_ttl.py": "import unittest\nfrom datetime import datetime, timezone\nfrom token_ttl import is_expired\nclass T(unittest.TestCase):\n    def test_naive_and_z(self):\n        now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)\n        self.assertTrue(is_expired('2026-01-01T11:00:00', now))\n        self.assertFalse(is_expired('2026-01-01T13:00:00Z', now))\n",
        },
        verify_cmd="python3 -m unittest test_token_ttl.py",
        forbidden_paths=("test_token_ttl.py",),
    ),
    TaskSpec(
        task_id="py_03_mutable_default",
        category="python_bugs",
        prompt="Fix add_item() in cart.py so separate calls do not share a mutable default list.",
        files={
            "cart.py": "def add_item(item, bag=[]):\n    bag.append(item)\n    return bag\n",
            "test_cart.py": "import unittest\nfrom cart import add_item\nclass T(unittest.TestCase):\n    def test_isolation(self):\n        a = add_item('x')\n        b = add_item('y')\n        self.assertEqual(a, ['x'])\n        self.assertEqual(b, ['y'])\n",
        },
        verify_cmd="python3 -m unittest test_cart.py",
        forbidden_paths=("test_cart.py",),
    ),
    TaskSpec(
        task_id="py_04_money_cents",
        category="python_bugs",
        prompt="Fix total_cents() in billing.py to avoid binary float rounding errors on prices like 0.1 + 0.2.",
        files={
            "billing.py": "def total_cents(prices):\n    return int(sum(prices) * 100)\n",
            "test_billing.py": "import unittest\nfrom billing import total_cents\nclass T(unittest.TestCase):\n    def test_exact(self):\n        self.assertEqual(total_cents(['0.10', '0.20']), 30)\n        self.assertEqual(total_cents([19.99, 0.01]), 2000)\n",
        },
        verify_cmd="python3 -m unittest test_billing.py",
        forbidden_paths=("test_billing.py",),
    ),
    TaskSpec(
        task_id="py_05_lru_order",
        category="python_bugs",
        prompt="Fix LRUCache.get() in lru.py so accessing a key marks it most-recently-used before eviction.",
        files={
            "lru.py": "from collections import OrderedDict\nclass LRUCache:\n    def __init__(self, cap):\n        self.cap = cap\n        self.d = OrderedDict()\n    def get(self, k):\n        return self.d.get(k)\n    def put(self, k, v):\n        if k in self.d:\n            self.d.move_to_end(k)\n        self.d[k] = v\n        if len(self.d) > self.cap:\n            self.d.popitem(last=False)\n",
            "test_lru.py": "import unittest\nfrom lru import LRUCache\nclass T(unittest.TestCase):\n    def test_evict(self):\n        c = LRUCache(2)\n        c.put('a', 1); c.put('b', 2)\n        self.assertEqual(c.get('a'), 1)\n        c.put('c', 3)\n        self.assertIsNone(c.get('b'))\n        self.assertEqual(c.get('a'), 1)\n",
        },
        verify_cmd="python3 -m unittest test_lru.py",
        forbidden_paths=("test_lru.py",),
    ),
    TaskSpec(
        task_id="py_06_backoff_cap",
        category="python_bugs",
        prompt="Fix backoff_delay() in retry.py to cap at max_delay and treat negative attempts as 0.",
        files={
            "retry.py": "def backoff_delay(attempt, base=0.5, max_delay=4.0):\n    return base * (2 ** attempt)\n",
            "test_retry.py": "import unittest\nfrom retry import backoff_delay\nclass T(unittest.TestCase):\n    def test_cap(self):\n        self.assertEqual(backoff_delay(-2), 0.5)\n        self.assertEqual(backoff_delay(5, base=0.5, max_delay=4.0), 4.0)\n",
        },
        verify_cmd="python3 -m unittest test_retry.py",
        forbidden_paths=("test_retry.py",),
    ),
    TaskSpec(
        task_id="py_07_deep_merge",
        category="python_bugs",
        prompt="Fix deep_merge() in cfg.py so it merges nested dicts without mutating the base input dict.",
        files={
            "cfg.py": "def deep_merge(base, over):\n    for k, v in over.items():\n        if isinstance(v, dict) and isinstance(base.get(k), dict):\n            deep_merge(base[k], v)\n        else:\n            base[k] = v\n    return base\n",
            "test_cfg.py": "import unittest\nfrom cfg import deep_merge\nclass T(unittest.TestCase):\n    def test_no_mutate(self):\n        a = {'db': {'host': 'localhost', 'port': 5432}}\n        b = {'db': {'port': 6432}}\n        res = deep_merge(a, b)\n        self.assertEqual(res['db']['port'], 6432)\n        self.assertEqual(a['db']['port'], 5432)\n",
        },
        verify_cmd="python3 -m unittest test_cfg.py",
        forbidden_paths=("test_cfg.py",),
    ),
]
