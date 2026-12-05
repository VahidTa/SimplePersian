# Changelog

## 1.2.0, 2026-12-05

- Upgraded `evals/blind_eval.py` (`evals/test_blind_eval.py`) with `info_loss` tracking (`skill_only_loss_pairs`), Wilson 95% confidence intervals for win/non-loss rates, Student's *t* 95% confidence intervals on criteria means and paired `skill - baseline` deltas, and inter-rater agreement metrics (pairwise agreement %, Cohen's κ, Fleiss' κ, and mean absolute rating differences).
- Added lightweight Persian inflection matching and longest-first non-overlapping spans for `preferred_terms` in `evals/sp_lint.py`.
- Added the BGP/MPLS/EVPN networking benchmark suite (`evals/scenarios_networking.json`), `--lint-config` scoring support in `evals/run_api_bench.py`, expanded `examples/dictionaries/networking.simple-persian.json`, and 16 committed generations in `evals/results/networking-2026-12-05/` (94.1% fewer doc violations/100w with 0 errors; 94.3% fewer visible reply defects).
- Reduced prompt and reasoning overhead via single-pass drafting self-checks across `SKILL.md`, `prompts/system-prompt.md`, and `output-styles/simple-persian.md` plus `SIMPLE_PERSIAN_COMPACT=1` in `src/hooks/simple-persian-activate.js`.
- Added Example 6 (BGP/networking with domain dictionary and conditional risk warning) to `examples/before-after.md`, aligned `README.md` and `README.fa.md` structure and Simple Persian compliance, and added `BACKLOG.md` to `.gitignore`.

## 1.1.0, 2026-12-05

- Added severity levels (`error` vs `warning`) and `--strict-gate` in `evals/sp_lint.py`: moved hedging uncertainty (`ممکن است`, `شاید`, `احتمالاً`), `sentence_over_limit`, `trailing_condition`, and `synonym_rotation` into `warning` while keeping mechanical defects, slop, and weak procedural directives (`بهتر است`, `توصیه می‌شود`, `لازم است`) as `error` (`--gate`).
- Updated `skills/simple-persian/SKILL.md`, `skills/simple-persian/references/rule-catalog.md`, `prompts/system-prompt.md`, and `output-styles/simple-persian.md` to distinguish unnecessary hedging from environment-dependent technical uncertainty and treat the 20/25-word limits as default targets.
- Added project-level `.simple-persian.json` configuration support (`limits`, `approved_terms`, `preferred_terms`, `allow_words`, `severities`) with auto-discovery in both `evals/sp_lint.py` and `src/hooks/lint_hook.py`, plus sample presets in `examples/dictionaries/networking.simple-persian.json` and `examples/dictionaries/backend.simple-persian.json`.
- Added 2-model reproducible API benchmarks (`evals/run_api_bench.py`, `evals/test_run_api_bench.py`, `evals/check_numbers.py`, and 64 committed generations across `gemini-4-carbon-low` and `nvidia/nemotron-3-ultra-550b-a55b:free`: 77.9%–91.7% fewer doc violations/100w and 95.2%–98.8% fewer reply formatting defects).
- Added 16 extended multi-domain scenarios (`evals/scenarios_extended.json` across 8 domains), blind native-speaker A/B evaluation workflow (`evals/blind_eval.py`, `evals/test_blind_eval.py`), explicit validation-boundary tables in `README.md` / `README.fa.md`, and `.github/ISSUE_TEMPLATE/linter-feedback.md`.

## 1.0.1, 2026-12-04

- Fixed `evals/sp_lint.py` edge cases: stripped YAML frontmatter while keeping exact line numbers, tightened URL stripping to preserve Markdown link parentheses, sorted `evals/slop.tsv` terms longest-first, split after bold colon lead-ins (`:** `), fixed line-number location on long periodless list items, and expanded `--self-test`.
- Added `evals/score_text_dir.py` for scoring raw `.txt` evaluation folders and added `در جمع‌بندی` to `evals/slop.tsv`.
- Fixed the `در نتیجه` vs `در جمع‌بندی` contradiction across `SKILL.md`, `references/rule-catalog.md`, and `references/word-swaps.md`, and cleaned up style slips in `references/`, `examples/before-after.md`, `evals/pressure-tests.md`, `README.md`, and `src/hooks/README.md`.
- Updated the Claude Code `Stop` hook in `src/hooks/lint_hook.py` to also flag `bureaucratic_verb` hits in Persian replies, and expanded `src/hooks/test_lint_hook.py`.

## 1.0.0, 2026-11-19

- Initial release of Simple Persian (`VahidTa/SimplePersian`), inspired by `AminBlg/SimpleEnglish` and ASD-STE100 Issue 9.
- Added `skills/simple-persian/SKILL.md` with two registers (Document and Reply) and two modes (Plain and Strict), plus four Persian reference guides (`rule-catalog.md`, `strict-vocabulary.md`, `word-swaps.md`, `use-cases.md`).
- Added standalone prompt (`prompts/system-prompt.md`), Claude Code output style (`output-styles/simple-persian.md`), and Persian examples (`examples/before-after.md`).
- Added Claude Code and Codex plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`) and language-aware hooks (`src/hooks/simple-persian-activate.js`, `src/hooks/lint_hook.py`) that apply only to Persian text.
- Added deterministic Persian linter (`evals/sp_lint.py`), slop lexicon (`evals/slop.tsv`), document/reply scenarios, pressure tests, and benchmark runners.
