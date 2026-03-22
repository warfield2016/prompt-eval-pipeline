#!/usr/bin/env python3
"""
prompt-eval — run prompts against test cases, score the outputs.

    python run_eval.py
    python run_eval.py --prompt-id summarizer_v1
    python run_eval.py --no-judge
    python run_eval.py --judge-model haiku
"""

import argparse
import shutil
import sys
from pathlib import Path

from eval_engine import load_prompts, load_test_cases, run_eval
from reporting import print_results, export_csv

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser(description="prompt evaluation runner")
    ap.add_argument("--prompts", type=Path, default=HERE / "prompts.yaml")
    ap.add_argument("--tests", type=Path, default=HERE / "test_cases.yaml")
    ap.add_argument("--prompt-id", type=str, default=None,
                    help="only run the prompt with this id")
    ap.add_argument("--no-judge", action="store_true",
                    help="skip model-based judging (heuristics only)")
    ap.add_argument("--judge-model", type=str, default="sonnet",
                    help="model to use for judging (default: sonnet)")
    ap.add_argument("--output-dir", type=Path, default=HERE / "results")
    args = ap.parse_args()

    if not shutil.which("claude"):
        sys.exit("Error: `claude` not found in PATH.")

    prompts = load_prompts(args.prompts)
    test_cases = load_test_cases(args.tests)

    if args.prompt_id:
        prompts = [p for p in prompts if p.id == args.prompt_id]
        if not prompts:
            sys.exit(f"No prompt with id '{args.prompt_id}'")

    judge = not args.no_judge
    mode = "checks + judge" if judge else "checks only"
    print(f"\n{len(prompts) * len(test_cases)} eval(s) ({mode})\n")

    results = run_eval(prompts, test_cases, use_judge=judge, judge_model=args.judge_model)
    print_results(results)

    out = export_csv(results, args.output_dir)
    print(f"\ncsv → {out}\n")


if __name__ == "__main__":
    main()
