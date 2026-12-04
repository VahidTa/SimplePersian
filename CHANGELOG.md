# Changelog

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
