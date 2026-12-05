# Simple Persian API Benchmark Results

## Documents (16 generations, average 68.2% fewer violations/100w)

| Model | n (base/skill) | Baseline viol/100w | Skill viol/100w | Reduction | Sent. len (base->skill) | Mean words (base->skill) | Output tok (base->skill) | Reasoning tok (base->skill) |
|---|---|---:|---:|---:|---|---|---|---|
| nvidia/nemotron-3-ultra-550b-a55b:free | 8/8 | 2.86 | 0.91 | 68.2% | 15.2 -> 11.2 | 117.9 -> 69.0 | 394 -> 946 | 138 -> 803 |

### Document violations by category (pooled across runs)

| Category | Baseline | Skill |
|---|---:|---:|
| sentence_over_limit | 9 | 0 |
| bureaucratic_verb | 1 | 2 |
| hedging | 1 | 0 |
| finglish_verb | 1 | 0 |
| semicolon | 2 | 0 |
| orthography | 5 | 2 |
| slop_word | 5 | 1 |
| synonym_rotation | 3 | 0 |

## Chat Replies (16 generations, average 98.8% fewer visible formatting defects)

| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | colloquial | bureaucratic | slop | openers | closers | Visible defects |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvidia/nemotron-3-ultra-550b-a55b:free | baseline | 8 | 489.8 | 42.5 | 5 | 255 | 59 | 113 | 2 | 1 | 4 | 0 | 0 | 432 |
| nvidia/nemotron-3-ultra-550b-a55b:free | skill | 8 | 135.9 | 11.5 | 0 | 5 | 0 | 0 | 0 | 2 | 2 | 0 | 0 | 5 |

## Method notes

- `evals/sp_lint.py` is a regex pass, not a morphological grammar parser.
- `Output tok` (`completion_tokens`) includes `reasoning_tokens` on reasoning models (`max_reasoning_tokens`: 1217). Mean prose word counts are reported separately.
- Reproduce or extend with additional models: `python3 evals/run_api_bench.py --out evals/results/openrouter-2026-12-05`.
- Re-score raw files offline: `python3 evals/run_api_bench.py --report-only --out evals/results/openrouter-2026-12-05`.
