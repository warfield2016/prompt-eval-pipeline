# prompt-eval

[![CI](https://github.com/warfield2016/prompt-eval-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/warfield2016/prompt-eval-pipeline/actions/workflows/ci.yml)

A lightweight CLI tool for systematically evaluating prompt variations against test cases. Instead of eyeballing outputs and guessing whether a prompt change helped, you define your prompts and expected behaviors in YAML, run `python run_eval.py`, and get a scored comparison table in your terminal plus a CSV export for deeper analysis.

## Why

Prompt engineering is mostly vibes until you add measurement. This tool gives you a repeatable eval loop:

1. Change a prompt
2. Run it against known inputs
3. Score the outputs (automatically)
4. Decide whether the change helped or hurt

Two scoring mechanisms work together:
- **Heuristic checks** — fast, deterministic, code-based (word count limits, keyword presence, PII detection)
- **Model-as-judge** — a separate model call grades the output against a rubric you define per test case, returning structured scores on criteria like accuracy, conciseness, and completeness

The combined score weights judge scores at 70% and heuristic checks at 30%, since quality judgments generally matter more than pass/fail checks.

## Setup

```bash
git clone https://github.com/warfield2016/prompt-eval-pipeline.git
cd prompt-eval-pipeline
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Requires the `claude` CLI in your PATH (ships with [Claude Code](https://docs.anthropic.com/en/docs/claude-code)).

## Usage

```bash
# run all prompts × all test cases (heuristics + judge)
python run_eval.py

# heuristics only — no judge calls, much faster
python run_eval.py --no-judge

# run a single prompt variant
python run_eval.py --prompt-id summarizer_v1

# use a different model for judging
python run_eval.py --judge-model haiku

# point at custom config files
python run_eval.py --prompts my_prompts.yaml --tests my_tests.yaml
```

Output looks like this:

```
4 eval(s) (checks + judge)

  [1/4] v1 — prose × fed_rate_hold → 1.00
  [2/4] v1 — prose × k8s_overview  → 1.00
  [3/4] v2 — bullets × fed_rate_hold → 1.00
  [4/4] v2 — bullets × k8s_overview  → 1.00

                          Eval Results
┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━┳━━━━━━━┳━━━━━━┓
┃ Prompt       ┃ Test Case     ┃ Checks ┃ Judge ┃ Score ┃ Time ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━╇━━━━━━━╇━━━━━━┩
│ v1 — prose   │ fed_rate_hold │  3/3   │ 5.0/5 │ 1.00  │ 7.2s │
│ v1 — prose   │ k8s_overview  │  3/3   │ 5.0/5 │ 1.00  │ 10.3s│
│ v2 — bullets │ fed_rate_hold │  3/3   │ 5.0/5 │ 1.00  │ 7.0s │
│ v2 — bullets │ k8s_overview  │  3/3   │ 5.0/5 │ 1.00  │ 8.8s │
└──────────────┴───────────────┴────────┴───────┴───────┴──────┘

csv → results/eval_20260322_184521.csv
```

Scores are color-coded in the terminal: green (≥ 0.8), yellow (0.5–0.8), red (< 0.5).

## Defining prompts

Prompts live in `prompts.yaml`. Each entry has a stable `id` for tracking across runs, a display `name`, the `model` to call, a `system` prompt, and a `template` with `{placeholder}` variables that get filled from test case inputs.

```yaml
prompts:
  - id: summarizer_v1
    name: "v1 — prose"
    model: sonnet
    system: "You are a concise summarizer."
    template: "Summarize the following in {max_sentences} sentences:\n\n{text}"
```

To compare prompt variants, just add more entries. To compare across models, duplicate an entry with a different `model` value.

## Defining test cases

Test cases live in `test_cases.yaml`. Each one specifies input variables, heuristic checks, and an optional judge rubric.

```yaml
test_cases:
  - id: fed_rate_hold
    description: "Short news article — Fed holds rates"
    inputs:
      text: "The Federal Reserve held interest rates steady..."
      max_sentences: "2"
    checks:
      heuristics:
        - type: max_words
          value: 80
        - type: contains_any
          values: ["Federal Reserve", "rate"]
        - type: no_pii
      judge_rubric: |
        Score on these criteria (1-5 each):
        1. Accuracy — faithfully represents the source
        2. Conciseness — roughly the requested length
        3. Completeness — captures the key facts
        Return ONLY valid JSON: {"accuracy": N, "conciseness": N, "completeness": N, "reasoning": "..."}
```

The judge rubric is freeform text — write whatever scoring criteria make sense for your use case. The only requirement is that the model returns JSON with numeric scores (1–5) and an optional `reasoning` field.

## Built-in heuristic checks

| Check | What it does | Config |
|-------|-------------|--------|
| `max_words` | Word count ≤ threshold | `value: 80` |
| `contains_any` | At least one keyword present | `values: ["term1", "term2"]` |
| `no_pii` | No SSNs, emails, or phone numbers | (no config) |

Adding a new check is one function + one dict entry in `scorers.py`.

## Project structure

```
├── run_eval.py       # cli entry point
├── eval_engine.py    # loads configs, runs the eval loop, computes scores
├── claude_cli.py     # thin wrapper around `claude -p`
├── scorers.py        # heuristic checks + model-as-judge
├── reporting.py      # terminal table (rich) + csv export
├── prompts.yaml      # prompt definitions
├── test_cases.yaml   # test cases with inputs, checks, rubrics
├── requirements.txt  # pyyaml, rich
└── results/          # csv output (gitignored)
```

## License

MIT
