import json
import re
from typing import Any

from claude_cli import call_claude


# ── heuristic checks ──────────────────────────────────────────────

def check_max_words(text, value, **_):
    return len(text.split()) <= value


def check_contains_any(text, values, **_):
    low = text.lower()
    return any(v.lower() in low for v in values)


def check_no_pii(text, **_):
    """Quick-and-dirty scan for SSNs, emails, phone numbers."""
    pii_patterns = [
        r"\b\d{3}-\d{2}-\d{4}\b",
        r"\b[\w.-]+@[\w.-]+\.\w+\b",
        r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
    ]
    return not any(re.search(p, text) for p in pii_patterns)


CHECKS = {
    "max_words": check_max_words,
    "contains_any": check_contains_any,
    "no_pii": check_no_pii,
}


def run_heuristics(response: str, checks: list[dict[str, Any]]) -> dict[str, bool]:
    out = {}
    for c in checks:
        fn = CHECKS.get(c["type"])
        if fn is None:
            out[c["type"]] = False
            continue
        kwargs = {k: v for k, v in c.items() if k != "type"}
        out[c["type"]] = fn(response, **kwargs)
    return out


# ── model-as-judge ────────────────────────────────────────────────

_JUDGE_SYSTEM = (
    "You are an expert evaluator. Score the response according to the rubric. "
    "Respond with ONLY valid JSON, no other text."
)

_JUDGE_TMPL = """\
## Source Text
{source_text}

## Response Under Review
{response}

## Scoring Rubric
{rubric}"""


def _extract_json(raw: str) -> dict:
    """Best-effort JSON extraction — handles bare JSON, fenced blocks, etc."""
    for attempt in [
        lambda: json.loads(raw),
        lambda: json.loads(re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL).group(1)),
        lambda: json.loads(re.search(r"\{[^{}]*\}", raw, re.DOTALL).group(0)),
    ]:
        try:
            return attempt()
        except (json.JSONDecodeError, AttributeError):
            continue
    return {}


def run_judge(response, source_text, rubric, model="sonnet"):
    prompt = _JUDGE_TMPL.format(source_text=source_text, response=response, rubric=rubric)
    raw, _ = call_claude(prompt, _JUDGE_SYSTEM, model)
    parsed = _extract_json(raw)

    reasoning = parsed.pop("reasoning", "")
    scores = {}
    for k, v in parsed.items():
        try:
            scores[k] = float(v)
        except (ValueError, TypeError):
            pass

    return scores, reasoning
