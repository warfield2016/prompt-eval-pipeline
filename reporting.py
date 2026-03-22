import csv
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table

from eval_engine import EvalResult

console = Console()


def _color(score: float) -> str:
    if score >= 0.8: return "green"
    if score >= 0.5: return "yellow"
    return "red"


def print_results(results: list[EvalResult]) -> None:
    tbl = Table(title="Eval Results", show_lines=True)
    tbl.add_column("Prompt", style="bold cyan", max_width=25)
    tbl.add_column("Test Case", max_width=20)
    tbl.add_column("Checks", justify="center")
    tbl.add_column("Judge", justify="center")
    tbl.add_column("Score", justify="center")
    tbl.add_column("Time", justify="right")

    for r in results:
        if r.heuristic_scores:
            ok = sum(r.heuristic_scores.values())
            tot = len(r.heuristic_scores)
            c = _color(ok / tot)
            h_cell = f"[{c}]{ok}/{tot}[/{c}]"
        else:
            h_cell = "[dim]-[/dim]"

        if r.judge_scores:
            avg = sum(r.judge_scores.values()) / len(r.judge_scores)
            c = _color(avg / 5)
            j_cell = f"[{c}]{avg:.1f}/5[/{c}]"
        else:
            j_cell = "[dim]-[/dim]"

        c = _color(r.total_score)
        tbl.add_row(
            r.prompt_name, r.test_case_id,
            h_cell, j_cell,
            f"[{c}]{r.total_score:.2f}[/{c}]",
            f"{r.latency_s:.1f}s",
        )

    console.print()
    console.print(tbl)

    if any(r.judge_reasoning for r in results):
        console.print("\n[bold]Reasoning:[/bold]")
        for r in results:
            if not r.judge_reasoning:
                continue
            console.print(f"  [cyan]{r.prompt_name}[/cyan] × [white]{r.test_case_id}[/white]:")
            console.print(f"    {r.judge_reasoning}\n")


def export_csv(results: list[EvalResult], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fpath = output_dir / f"eval_{ts}.csv"

    h_keys = sorted({k for r in results for k in r.heuristic_scores})
    j_keys = sorted({k for r in results for k in r.judge_scores})

    cols = (
        ["prompt_id", "prompt_name", "test_case_id", "test_case_desc"]
        + [f"check_{k}" for k in h_keys]
        + [f"judge_{k}" for k in j_keys]
        + ["total_score", "latency_s", "response", "reasoning"]
    )

    with open(fpath, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in results:
            row = {
                "prompt_id": r.prompt_id,
                "prompt_name": r.prompt_name,
                "test_case_id": r.test_case_id,
                "test_case_desc": r.test_case_desc,
                "total_score": f"{r.total_score:.4f}",
                "latency_s": f"{r.latency_s:.2f}",
                "response": r.response_text,
                "reasoning": r.judge_reasoning,
            }
            row.update({f"check_{k}": r.heuristic_scores.get(k, "") for k in h_keys})
            row.update({f"judge_{k}": r.judge_scores.get(k, "") for k in j_keys})
            w.writerow(row)

    return fpath
