from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from claude_cli import call_claude
from scorers import run_heuristics, run_judge


@dataclass
class Prompt:
    id: str
    name: str
    model: str
    system: str
    template: str


@dataclass
class TestCase:
    id: str
    description: str
    inputs: dict[str, str]
    heuristics: list[dict[str, Any]]
    judge_rubric: str


@dataclass
class EvalResult:
    prompt_id: str
    prompt_name: str
    test_case_id: str
    test_case_desc: str
    response_text: str
    heuristic_scores: dict[str, bool]
    judge_scores: dict[str, float]
    judge_reasoning: str
    latency_s: float
    total_score: float


# ── config loading ────────────────────────────────────────────────

def load_prompts(path: Path) -> list[Prompt]:
    raw = yaml.safe_load(path.read_text())
    return [Prompt(**p) for p in raw["prompts"]]


def load_test_cases(path: Path) -> list[TestCase]:
    raw = yaml.safe_load(path.read_text())
    return [
        TestCase(
            id=tc["id"],
            description=tc["description"],
            inputs=tc["inputs"],
            heuristics=tc["checks"].get("heuristics", []),
            judge_rubric=tc["checks"].get("judge_rubric", ""),
        )
        for tc in raw["test_cases"]
    ]


# ── scoring ───────────────────────────────────────────────────────

def _combined_score(h_scores, j_scores, h_w=0.3, j_w=0.7):
    h_rate = sum(h_scores.values()) / len(h_scores) if h_scores else 1.0

    if j_scores:
        j_norm = (sum(j_scores.values()) / len(j_scores)) / 5.0
    else:
        j_norm, j_w, h_w = 0.0, 0.0, 1.0

    denom = h_w + j_w
    return (h_w * h_rate + j_w * j_norm) / denom if denom else 0.0


# ── main loop ─────────────────────────────────────────────────────

def run_eval(prompts, test_cases, use_judge=True, judge_model="sonnet"):
    results = []
    n = len(prompts) * len(test_cases)
    idx = 0

    for prompt in prompts:
        for tc in test_cases:
            idx += 1
            print(f"  [{idx}/{n}] {prompt.name} × {tc.id} ", end="", flush=True)

            rendered = prompt.template.format(**tc.inputs)
            response, latency = call_claude(rendered, prompt.system, prompt.model)

            h = run_heuristics(response, tc.heuristics)

            j, reasoning = {}, ""
            if use_judge and tc.judge_rubric:
                src = tc.inputs.get("text", str(tc.inputs))
                j, reasoning = run_judge(response, src, tc.judge_rubric, judge_model)

            score = _combined_score(h, j)
            print(f"→ {score:.2f}")

            results.append(EvalResult(
                prompt_id=prompt.id, prompt_name=prompt.name,
                test_case_id=tc.id, test_case_desc=tc.description,
                response_text=response,
                heuristic_scores=h, judge_scores=j,
                judge_reasoning=reasoning,
                latency_s=latency, total_score=score,
            ))

    return results
