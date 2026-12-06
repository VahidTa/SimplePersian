# Changelog

[نسخهٔ فارسی (CHANGELOG.fa.md)](CHANGELOG.fa.md)

## 1.3.0, 2026-12-06

- Added line-preserving HTML stripping (`_strip_html`) and HTML fixture tests to `evals/sp_lint.py`.
- Added ZWNJ and ezafe orthography checks (`BROKEN_BE_ADV`, `BROKEN_JABEJAYI`, `BROKEN_HE_YE`) to `evals/sp_lint.py` and re-scored all three benchmarks.
- Archived 16 Paknevis networking outputs and `PAKNEVIS.md` under `evals/results/networking-2026-12-05/paknevis/`.
- Expanded `evals/blind_eval.py` to five criteria (`clarity`, `naturalness`, `accuracy`, `completeness`, `readability`) and added human-evaluation tests.
- Moved networking benchmark results into `README.md`, `README.fa.md`, and `evals/check_numbers.py`.
- Added `CHANGELOG.fa.md` with strict-gate CI enforcement and rewrote `CHANGELOG.md` and `README.md` to follow ASD-STE100 rules.
- Refined `SKILL.md`, `prompts/system-prompt.md`, and `output-styles/simple-persian.md` to protect code indentation, step order, HTML UI icons, natural terms, and audience-fit definitions.

## 1.2.0, 2026-12-05

- Added `info_loss` tracking and `skill_only_loss_pairs` reporting in `evals/blind_eval.py` and `evals/test_blind_eval.py`.
- Added 95% Wilson confidence intervals for win rates and Student's *t* confidence intervals for criterion means and paired deltas in `evals/blind_eval.py`.
- Added inter-rater agreement metrics (pairwise agreement, Cohen's kappa, Fleiss' kappa, and mean rating differences) in `evals/blind_eval.py`.
- Added Persian inflection suffix matching and longest-first non-overlapping spans for `preferred_terms` in `evals/sp_lint.py`.
- Added the 8-scenario networking benchmark (`evals/scenarios_networking.json`) covering BGP, MPLS, EVPN, and troubleshooting runbooks.
- Added `--lint-config` scoring to `evals/run_api_bench.py`, expanded `examples/dictionaries/networking.simple-persian.json`, and committed 16 runs under `evals/results/networking-2026-12-05/`.
- Replaced mechanical word-counting in `SKILL.md`, `prompts/system-prompt.md`, and `output-styles/simple-persian.md` with single-pass drafting checks.
- Added `SIMPLE_PERSIAN_COMPACT=1` to `src/hooks/simple-persian-activate.js` and verified both full and compact prompts via live ablation tests.
- Added Example 6 (networking change with conditional risk) to `examples/before-after.md`, synced both READMEs, and added `BACKLOG.md` to `.gitignore`.

## 1.1.0, 2026-12-05

- Split `evals/sp_lint.py` violations into `error` and `warning` severities, and added `--strict-gate` alongside `--gate`.
- Moved hedging (`ممکن است`, `شاید`, `احتمالاً`), `sentence_over_limit`, `trailing_condition`, and `synonym_rotation` into `warning`.
- Updated `SKILL.md`, `rule-catalog.md`, `prompts/system-prompt.md`, and `output-styles/simple-persian.md` to allow `ممکن است` in explicit environment warnings.
- Treated the 20-word and 25-word sentence limits as default targets in the skill and reference rules.
- Added `.simple-persian.json` config discovery (`limits`, `approved_terms`, `preferred_terms`, `allow_words`, `severities`) to `evals/sp_lint.py` and `src/hooks/lint_hook.py`.
- Added sample dictionaries in `examples/dictionaries/networking.simple-persian.json` and `examples/dictionaries/backend.simple-persian.json`.
- Committed 64 benchmark generations across `gemini-4-carbon-low` and `nvidia/nemotron-3-ultra-550b-a55b:free` under `evals/results/`, plus `evals/check_numbers.py`.
- Added 16 multi-domain scenarios (`evals/scenarios_extended.json`), `evals/blind_eval.py`, validation-boundary tables in both READMEs, and `.github/ISSUE_TEMPLATE/linter-feedback.md`.

## 1.0.1, 2026-12-04

- Fixed `evals/sp_lint.py` frontmatter stripping, URL bounds, longest-first `evals/slop.tsv` sorting, bold colon splits, and bullet line numbers.
- Expanded `--self-test` in `evals/sp_lint.py`.
- Added `evals/score_text_dir.py` for scoring raw text folders and added `در جمع‌بندی` to `evals/slop.tsv`.
- Fixed the `در نتیجه` and `در جمع‌بندی` rule conflict across `SKILL.md`, `rule-catalog.md`, and `word-swaps.md`.
- Cleaned style slips in `references/`, `examples/before-after.md`, `evals/pressure-tests.md`, `README.md`, and `src/hooks/README.md`.
- Updated the `Stop` hook in `src/hooks/lint_hook.py` to flag `bureaucratic_verb` hits in Persian replies, and expanded `src/hooks/test_lint_hook.py`.

## 1.0.0, 2026-11-19

- Published the initial release of Simple Persian (`VahidTa/SimplePersian`), inspired by `AminBlg/SimpleEnglish` and ASD-STE100 Issue 9.
- Added `skills/simple-persian/SKILL.md` with Document and Reply registers, Plain and Strict modes, and four Persian reference guides.
- Added standalone prompt (`prompts/system-prompt.md`), Claude Code output style (`output-styles/simple-persian.md`), and `examples/before-after.md`.
- Added Claude Code and Codex plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`) and Persian-aware hooks under `src/hooks/`.
- Added `evals/sp_lint.py`, `evals/slop.tsv`, document and reply scenarios, pressure tests, and benchmark runners.
