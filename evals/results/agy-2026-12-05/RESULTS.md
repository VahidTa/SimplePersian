# Simple Persian API Benchmark Results

## Documents (16 generations, average 92.0% fewer violations/100w)

| Model | n (base/skill) | Baseline viol/100w | Skill viol/100w | Reduction | Sent. len (base->skill) | Mean words (base->skill) | Output tok (base->skill) | Reasoning tok (base->skill) |
|---|---|---:|---:|---:|---|---|---|---|
| gemini-4-carbon-low | 8/8 | 2.64 | 0.21 | 92.0% | 19.4 -> 12.6 | 104.2 -> 116.6 | 260 -> 226 | 0 -> 0 |

### Document violations by category (pooled across runs)

| Category | Baseline | Skill |
|---|---:|---:|
| sentence_over_limit | 16 | 1 |
| bureaucratic_verb | 1 | 0 |
| semicolon | 1 | 0 |
| orthography | 1 | 0 |
| slop_word | 2 | 1 |
| synonym_rotation | 1 | 0 |

## Chat Replies (16 generations, average 95.2% fewer visible formatting defects)

| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | colloquial | bureaucratic | slop | openers | closers | Visible defects |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-4-carbon-low | baseline | 8 | 465.6 | 25.5 | 1 | 105 | 37 | 67 | 0 | 3 | 2 | 0 | 0 | 210 |
| gemini-4-carbon-low | skill | 8 | 217.0 | 11.4 | 0 | 0 | 0 | 10 | 0 | 0 | 1 | 0 | 0 | 10 |

## Method notes

- `evals/sp_lint.py` is a regex pass, not a morphological grammar parser.
- `Output tok` (`completion_tokens`) includes `reasoning_tokens` on reasoning models (`max_reasoning_tokens`: 0). Mean prose word counts are reported separately.
- Reproduce or extend with additional models: `python3 evals/run_api_bench.py --out evals/results/agy-2026-12-05`.
- Re-score raw files offline: `python3 evals/run_api_bench.py --report-only --out evals/results/agy-2026-12-05`.
