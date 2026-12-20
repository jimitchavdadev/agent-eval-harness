# Project State — `agent-eval-harness`

- **Status**: Phases 1–4 Complete, verified E2E across all 25 tasks, and merged to `main`
- **Active Branch**: `main` (merged from `feat/implementation-phases`)
- **Last Verified Commands**:
  - `python3 -m unittest discover -s tests -v`: `Ran 4 tests in 21.612s — OK`
  - CLI E2E `run` / `replay` / `compare`:
    - Baseline: `12/25 (48.0%)` | Variant: `15/25 (60.0%)`
    - `Replayed 25 tasks: 25/25 deterministic matches`
    - `Improved (4)` vs `Silently Broke / Regressed (1): ['sec_05_shell_quoting']`
- **Folder Size Cap**: < 1 GB (currently `1.1M`)

## Where We Left Off
Full 25-task automated eval, JSONL trace logger, deterministic replay engine, and A/B regression diff harness is implemented and verified.

## Resume Checklist & Next Ideas
1. Run `python3 -m unittest discover -s tests -v`.
2. Point `--adapter http --base-url ... --model ...` at any OpenAI-compatible model or `llm-gateway` instance to evaluate real model prompt changes.
3. Next ideas: pass@k multi-sample runner and LLM-as-judge rubric grader for open-ended refactors.
