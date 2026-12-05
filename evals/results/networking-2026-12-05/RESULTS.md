# Simple Persian API Benchmark Results

## Documents (12 generations, average 80.9% fewer violations/100w)

| Model | n (base/skill) | Baseline viol/100w | Skill viol/100w | Reduction | Sent. len (base->skill) | Mean words (base->skill) | Output tok (base->skill) | Reasoning tok (base->skill) |
|---|---|---:|---:|---:|---|---|---|---|
| gemini-4-carbon-low | 6/6 | 3.93 | 0.75 | 80.9% | 19.3 -> 15.3 | 165.3 -> 156.5 | 326 -> 308 | 0 -> 0 |

### Document violations by category (pooled across runs)

| Category | Baseline | Skill |
|---|---:|---:|
| sentence_over_limit | 22 | 2 |
| bureaucratic_verb | 3 | 0 |
| semicolon | 2 | 0 |
| orthography | 4 | 5 |
| slop_word | 4 | 0 |
| synonym_rotation | 1 | 0 |
| preferred_term | 3 | 0 |

## Chat Replies (4 generations, average 94.3% fewer visible formatting defects)

| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | colloquial | bureaucratic | slop | openers | closers | Visible defects |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-4-carbon-low | baseline | 2 | 814.5 | 36.5 | 0 | 46 | 11 | 31 | 0 | 5 | 3 | 0 | 0 | 88 |
| gemini-4-carbon-low | skill | 2 | 243.0 | 12.0 | 0 | 0 | 0 | 5 | 0 | 0 | 1 | 0 | 0 | 5 |

## Method notes

- `evals/sp_lint.py` is a regex pass, not a morphological grammar parser.
- `Output tok` (`completion_tokens`) includes `reasoning_tokens` on reasoning models (`max_reasoning_tokens`: 0). Mean prose word counts are reported separately.
- Linted with project override config: `examples/dictionaries/networking.simple-persian.json`.
- Reproduce or extend with additional models: `python3 evals/run_api_bench.py --out evals/results/networking-2026-12-05`.
- Re-score raw files offline: `python3 evals/run_api_bench.py --report-only --out evals/results/networking-2026-12-05`.
