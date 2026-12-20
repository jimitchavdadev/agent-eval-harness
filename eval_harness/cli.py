import argparse
import sys
from pathlib import Path

from eval_harness.adapters import baseline_adapter, make_http_adapter, variant_adapter
from eval_harness.compare import compare_runs, format_compare_report
from eval_harness.replay import replay_trace_file
from eval_harness.runner import run_eval_suite
from eval_harness.tasks import load_all_tasks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agent eval, replay, and A/B diff harness")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-tasks", help="List all 25 eval tasks")

    p_run = sub.add_parser("run", help="Run all 25 tasks and record JSONL traces")
    p_run.add_argument("--adapter", choices=["baseline", "variant", "http"], default="baseline")
    p_run.add_argument("--out", required=True, help="Output JSONL trace file")
    p_run.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    p_run.add_argument("--model", default="gpt-4o-mini")
    p_run.add_argument("--api-key", default="")
    p_run.add_argument("--system-prompt", default="Fix the workspace bug and verify tests pass.")

    p_rep = sub.add_parser("replay", help="Deterministically replay a JSONL trace file")
    p_rep.add_argument("--trace", required=True)

    p_cmp = sub.add_parser("compare", help="Compare baseline vs variant JSONL runs")
    p_cmp.add_argument("--baseline", required=True)
    p_cmp.add_argument("--variant", required=True)

    args = parser.parse_args(argv)
    tasks = load_all_tasks()

    if args.cmd == "list-tasks":
        for i, t in enumerate(tasks, 1):
            print(f"{i:2d}. [{t.category}] {t.task_id}: {t.prompt}")
        return 0

    if args.cmd == "run":
        if args.adapter == "baseline":
            adapter = baseline_adapter
        elif args.adapter == "variant":
            adapter = variant_adapter
        else:
            adapter = make_http_adapter(args.base_url, args.model, args.api_key, args.system_prompt)
        results = run_eval_suite(tasks, adapter, run_label=args.adapter, out_jsonl=Path(args.out))
        passed = sum(1 for r in results if r.passed)
        print(f"Completed {len(results)} tasks ({args.adapter}): {passed}/{len(results)} passed -> {args.out}")
        return 0

    if args.cmd == "replay":
        outcomes = replay_trace_file(Path(args.trace))
        matches = sum(1 for o in outcomes if o.deterministic_match)
        print(f"Replayed {len(outcomes)} tasks: {matches}/{len(outcomes)} deterministic matches")
        return 0 if matches == len(outcomes) else 1

    if args.cmd == "compare":
        report = compare_runs(Path(args.baseline), Path(args.variant))
        print(format_compare_report(report))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
