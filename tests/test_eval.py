"""Offline tests: the model call is replaced, so no CLI or account is needed."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import eval_engine
import scorers


def test_word_limit_and_keywords():
    checks = [{"type": "max_words", "value": 3}, {"type": "contains_any", "values": ["Rate"]}]
    assert scorers.run_heuristics("rates held today", checks) == {"max_words": True, "contains_any": True}
    assert scorers.run_heuristics("one two three four", checks) == {"max_words": False, "contains_any": False}


@pytest.mark.parametrize("text", ["mail me at a.b@example.com", "SSN 123-45-6789", "call 555-123-4567"])
def test_personal_data_is_caught(text):
    assert not scorers.check_no_pii(text)


def test_an_unknown_check_fails_instead_of_passing():
    assert scorers.run_heuristics("text", [{"type": "typo_check"}]) == {"typo_check": False}


@pytest.mark.parametrize("raw", ['{"accuracy": 4}', '```json\n{"accuracy": 4}\n```', 'Here: {"accuracy": 4} done'])
def test_judge_scores_are_read_from_any_format(raw):
    assert scorers._extract_json(raw) == {"accuracy": 4}


def test_score_weights_judge_over_checks():
    assert eval_engine._combined_score({"a": True, "b": False}, {"x": 5.0}) == pytest.approx(0.85)
    assert eval_engine._combined_score({"a": True, "b": False}, {}) == 0.5


def test_full_run_with_the_shipped_config(monkeypatch):
    answer = lambda *_, **__: ("The Federal Reserve held rates. Kubernetes runs containers.", 0.1)
    monkeypatch.setattr(eval_engine, "call_claude", answer)
    prompts = eval_engine.load_prompts(ROOT / "prompts.yaml")
    cases = eval_engine.load_test_cases(ROOT / "test_cases.yaml")
    results = eval_engine.run_eval(prompts, cases, use_judge=False)
    assert len(results) == len(prompts) * len(cases)
    assert all(0 <= r.total_score <= 1 for r in results)
