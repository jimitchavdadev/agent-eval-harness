import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CompareReport:
    baseline_pass: int
    variant_pass: int
    total: int
    improved: list[str]
    regressed: list[str]
    unchanged_pass: list[str]
    unchanged_fail: list[str]
    token_delta: int
    p95_latency_delta_ms: float
    baseline_failures: dict[str, int]
    variant_failures: dict[str, int]


def _percentile(vals: list[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def _load_jsonl(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            records[obj["task_id"]] = obj
    return records


def compare_runs(baseline_path: Path, variant_path: Path) -> CompareReport:
    base = _load_jsonl(baseline_path)
    var = _load_jsonl(variant_path)
    common = sorted(set(base.keys()) & set(var.keys()))

    improved, regressed, same_ok, same_fail = [], [], [], []
    base_fail_modes: Counter[str] = Counter()
    var_fail_modes: Counter[str] = Counter()

    for tid in common:
        b_ok = bool(base[tid]["passed"])
        v_ok = bool(var[tid]["passed"])
        if not b_ok:
            base_fail_modes[base[tid]["failure_mode"]] += 1
        if not v_ok:
            var_fail_modes[var[tid]["failure_mode"]] += 1
        if not b_ok and v_ok:
            improved.append(tid)
        elif b_ok and not v_ok:
            regressed.append(tid)
        elif b_ok and v_ok:
            same_ok.append(tid)
        else:
            same_fail.append(tid)

    base_tok = sum(base[t]["prompt_tokens"] + base[t]["completion_tokens"] for t in common)
    var_tok = sum(var[t]["prompt_tokens"] + var[t]["completion_tokens"] for t in common)
    base_p95 = _percentile([float(base[t]["latency_ms"]) for t in common], 95.0)
    var_p95 = _percentile([float(var[t]["latency_ms"]) for t in common], 95.0)

    return CompareReport(
        baseline_pass=sum(1 for t in common if base[t]["passed"]),
        variant_pass=sum(1 for t in common if var[t]["passed"]),
        total=len(common),
        improved=improved,
        regressed=regressed,
        unchanged_pass=same_ok,
        unchanged_fail=same_fail,
        token_delta=var_tok - base_tok,
        p95_latency_delta_ms=round(var_p95 - base_p95, 2),
        baseline_failures=dict(base_fail_modes),
        variant_failures=dict(var_fail_modes),
    )


def format_compare_report(r: CompareReport) -> str:
    b_pct = (100.0 * r.baseline_pass / r.total) if r.total else 0.0
    v_pct = (100.0 * r.variant_pass / r.total) if r.total else 0.0
    lines = [
        f"Eval A/B Comparison ({r.total} tasks)",
        f"  Baseline pass: {r.baseline_pass}/{r.total} ({b_pct:.1f}%)",
        f"  Variant  pass: {r.variant_pass}/{r.total} ({v_pct:.1f}%)",
        f"  Improved ({len(r.improved)}): {r.improved}",
        f"  Silently Broke / Regressed ({len(r.regressed)}): {r.regressed}",
        f"  Token delta: {r.token_delta:+d} | p95 latency delta: {r.p95_latency_delta_ms:+.2f} ms",
        f"  Baseline failure modes: {r.baseline_failures}",
        f"  Variant  failure modes: {r.variant_failures}",
    ]
    return "\n".join(lines)
