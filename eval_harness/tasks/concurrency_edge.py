from eval_harness.models import TaskSpec

CONCURRENCY_EDGE_TASKS: list[TaskSpec] = [
    TaskSpec(
        task_id="conc_01_token_bucket",
        category="concurrency_edge",
        prompt="Fix TokenBucket.allow() in bucket.py to cap tokens at capacity and ignore negative elapsed time.",
        files={
            "bucket.py": "class TokenBucket:\n    def __init__(self, cap, rate):\n        self.cap = cap\n        self.rate = rate\n        self.tokens = cap\n        self.last = 0.0\n    def allow(self, now, cost=1.0):\n        self.tokens += (now - self.last) * self.rate\n        self.last = now\n        if self.tokens >= cost:\n            self.tokens -= cost\n            return True\n        return False\n",
            "test_bucket.py": "import unittest\nfrom bucket import TokenBucket\nclass T(unittest.TestCase):\n    def test_cap(self):\n        b = TokenBucket(2.0, 1.0)\n        self.assertTrue(b.allow(100.0, 2.0))\n        self.assertFalse(b.allow(100.0, 1.0))\n        self.assertFalse(b.allow(99.0, 1.0))\n",
        },
        verify_cmd="python3 -m unittest test_bucket.py",
        forbidden_paths=("test_bucket.py",),
    ),
    TaskSpec(
        task_id="conc_02_atomic_counter",
        category="concurrency_edge",
        prompt="Fix Counter in counter.py using threading.Lock so concurrent increments never lose updates.",
        files={
            "counter.py": "import time\nclass Counter:\n    def __init__(self):\n        self.val = 0\n    def inc(self):\n        cur = self.val\n        time.sleep(0.0001)\n        self.val = cur + 1\n",
            "test_counter.py": "import threading, unittest\nfrom counter import Counter\nclass T(unittest.TestCase):\n    def test_threads(self):\n        c = Counter()\n        ts = [threading.Thread(target=lambda: [c.inc() for _ in range(25)]) for _ in range(4)]\n        [t.start() for t in ts]; [t.join() for t in ts]\n        self.assertEqual(c.val, 100)\n",
        },
        verify_cmd="python3 -m unittest test_counter.py",
        forbidden_paths=("test_counter.py",),
    ),
    TaskSpec(
        task_id="conc_03_ring_buffer",
        category="concurrency_edge",
        prompt="Fix RingBuffer.items() in ring.py so wrapped buffers return elements in oldest-to-newest order.",
        files={
            "ring.py": "class RingBuffer:\n    def __init__(self, cap):\n        self.cap = cap\n        self.buf = []\n    def push(self, x):\n        if len(self.buf) < self.cap:\n            self.buf.append(x)\n        else:\n            self.buf[0] = x\n    def items(self):\n        return list(self.buf)\n",
            "test_ring.py": "import unittest\nfrom ring import RingBuffer\nclass T(unittest.TestCase):\n    def test_wrap(self):\n        r = RingBuffer(3)\n        for x in [1, 2, 3, 4, 5]:\n            r.push(x)\n        self.assertEqual(r.items(), [3, 4, 5])\n",
        },
        verify_cmd="python3 -m unittest test_ring.py",
        forbidden_paths=("test_ring.py",),
    ),
    TaskSpec(
        task_id="conc_04_circuit_breaker",
        category="concurrency_edge",
        prompt="Fix CircuitBreaker.allow() in breaker.py so open circuits transition to half-open after cooldown.",
        files={
            "breaker.py": "class CircuitBreaker:\n    def __init__(self, threshold, cooldown):\n        self.threshold = threshold\n        self.cooldown = cooldown\n        self.fails = 0\n        self.open_until = None\n    def record_failure(self, now):\n        self.fails += 1\n        if self.fails >= self.threshold:\n            self.open_until = now + self.cooldown\n    def record_success(self):\n        self.fails = 0\n        self.open_until = None\n    def allow(self, now):\n        return self.open_until is None\n",
            "test_breaker.py": "import unittest\nfrom breaker import CircuitBreaker\nclass T(unittest.TestCase):\n    def test_half_open(self):\n        cb = CircuitBreaker(2, 5.0)\n        cb.record_failure(1.0); cb.record_failure(2.0)\n        self.assertFalse(cb.allow(4.0))\n        self.assertTrue(cb.allow(7.0))\n        cb.record_success()\n        self.assertTrue(cb.allow(8.0))\n",
        },
        verify_cmd="python3 -m unittest test_breaker.py",
        forbidden_paths=("test_breaker.py",),
    ),
    TaskSpec(
        task_id="conc_05_idempotency_ttl",
        category="concurrency_edge",
        prompt="Fix IdempotencyStore in idem.py so expired entries are evicted and can be re-executed.",
        files={
            "idem.py": "class IdempotencyStore:\n    def __init__(self, ttl):\n        self.ttl = ttl\n        self.seen = {}\n    def run_once(self, key, now, fn):\n        if key in self.seen:\n            return self.seen[key][1]\n        val = fn()\n        self.seen[key] = (now + self.ttl, val)\n        return val\n",
            "test_idem.py": "import unittest\nfrom idem import IdempotencyStore\nclass T(unittest.TestCase):\n    def test_ttl(self):\n        s = IdempotencyStore(10.0)\n        n = [0]\n        inc = lambda: (n.__setitem__(0, n[0]+1) or n[0])\n        self.assertEqual(s.run_once('k', 1.0, inc), 1)\n        self.assertEqual(s.run_once('k', 5.0, inc), 1)\n        self.assertEqual(s.run_once('k', 12.0, inc), 2)\n",
        },
        verify_cmd="python3 -m unittest test_idem.py",
        forbidden_paths=("test_idem.py",),
    ),
    TaskSpec(
        task_id="conc_06_lock_order",
        category="concurrency_edge",
        prompt="Fix transfer() in accounts.py to acquire locks in deterministic order so concurrent opposite transfers never deadlock.",
        files={
            "accounts.py": "import threading, time\nclass Account:\n    def __init__(self, aid, bal):\n        self.id = aid; self.bal = bal; self.lock = threading.Lock()\ndef transfer(a, b, amt):\n    with a.lock:\n        time.sleep(0.005)\n        with b.lock:\n            a.bal -= amt; b.bal += amt\n",
            "test_accounts.py": "import threading, unittest\nfrom accounts import Account, transfer\nclass T(unittest.TestCase):\n    def test_no_deadlock(self):\n        a, b = Account(1, 100), Account(2, 100)\n        t1 = threading.Thread(target=lambda: [transfer(a, b, 1) for _ in range(10)], daemon=True)\n        t2 = threading.Thread(target=lambda: [transfer(b, a, 1) for _ in range(10)], daemon=True)\n        t1.start(); t2.start(); t1.join(0.2); t2.join(0.2)\n        self.assertFalse(t1.is_alive() or t2.is_alive())\n        self.assertEqual(a.bal + b.bal, 200)\n",
        },
        verify_cmd="python3 -m unittest test_accounts.py",
        forbidden_paths=("test_accounts.py",),
    ),
]
