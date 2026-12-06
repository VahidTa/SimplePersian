<p align="center">
  <strong>Plain, unambiguous Persian technical prose instead of AI slop and bureaucratic padding.</strong>
</p>

<p align="center">
  An agent skill that makes LLMs write clear Persian technical docs and chat replies,<br>
  inspired by <a href="https://www.asd-ste100.org/">ASD-STE100 Simplified Technical English</a> and <a href="https://github.com/AminBlg/SimpleEnglish">AminBlg/SimpleEnglish</a>.<br>
  Plain Persian by default, controlled vocabulary on request. Applies only to Persian output.
</p>

<p align="center">
  <a href="README.fa.md"><img src="https://img.shields.io/badge/README-%D9%81%D8%A7%D8%B1%D8%B3%DB%8C-teal?style=flat" alt="Persian README"></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/SKILL.md-open_standard-blue?style=flat" alt="Agent Skills"></a>
  <a href="skills/simple-persian/SKILL.md"><img src="https://img.shields.io/badge/version-1.3.0-blue?style=flat" alt="version 1.3.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-lightgrey?style=flat" alt="Apache-2.0"></a>
</p>

[نسخهٔ فارسی (README.fa.md)](README.fa.md) | [Changelog](CHANGELOG.md) | [تاریخچهٔ تغییرات](CHANGELOG.fa.md)

Works in agents that read the [Agent Skills standard](https://agentskills.io): Claude Code, Cursor, VS Code Copilot, OpenAI Codex, Gemini CLI, Goose, and OpenCode. Zero external dependencies, Apache-2.0.

## Install

Any agent, with the [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add VahidTa/SimplePersian
```

This installs the skill only. It does not install the session hook or the output style below. Use the Claude Code plugin for those.

Claude Code plugin, with the `SessionStart`, `PostToolUse`, and `Stop` hooks plus the output style:

```bash
claude plugin marketplace add VahidTa/SimplePersian && claude plugin install simple-persian@simple-persian
```

The output style is named `simple-persian:simple-persian`. Select it with `/config` under Output style, or put `{"outputStyle": "simple-persian:simple-persian"}` in `~/.claude/settings.json`.

Codex plugin, with the `SessionStart` hook:

```bash
codex plugin marketplace add VahidTa/SimplePersian
codex plugin add simple-persian@simple-persian
```

Codex asks you to trust the hook before its first run. The hooks need Node.js (and Python 3 for the Claude Code `PostToolUse` and `Stop` advisory checks). Details in [`src/hooks/README.md`](src/hooks/README.md).

No skill support? Paste the rule block of [`prompts/system-prompt.md`](prompts/system-prompt.md) into your system prompt, `AGENTS.md`, or `.cursorrules`. The file ends with a short token-budget variant for tight context limits.

## Language scope

Developers who write Persian docs still run English sessions most of the time. Simple Persian applies only when the agent writes, rewrites, or replies in Persian, and never forces English sessions into Persian. The Claude Code `PostToolUse` and `Stop` hooks also detect Persian characters first, so they skip English-only Markdown files and English replies silently.

## See it

Left is typical unedited AI Persian output. Right is the same content rewritten with Simple Persian rules.

<table>
<tr>
<th width="50%">Without skill</th>
<th width="50%">With skill</th>
</tr>
<tr>
<td valign="top" dir="rtl">

> ابزار sqlpipe یک راه‌حل قدرتمند و جامع است که به شما امکان می‌دهد به‌طور یکپارچه و بدون دردسر جداول Postgres را به S3 منتقل نمایید. قبل از شروع کار، بهتر است اطمینان حاصل کنید که دسترسی‌های AWS شما به‌درستی پیکربندی شده‌اند — این امر برای جلوگیری از خطاهای احتمالی بسیار حیاتی می‌باشد.

</td>
<td valign="top" dir="rtl">

> ابزار `sqlpipe` جدول‌های Postgres را به S3 کپی می‌کند و به یک فایل پیکربندی نیاز دارد.
>
> پیش از شروع، مطمئن شوید که گواهی‌های AWS شما درست هستند. اگر گواهی‌ها نادرست باشند، سرویس S3 بارگذاری را با خطای دسترسی رد می‌کند.

</td>
</tr>
</table>

More rewrites in [`examples/before-after.md`](examples/before-after.md): READMEs, troubleshooting guides, error messages, incident reports, release notes, and network runbooks with conditional warnings.

## Benchmarks

`python3 evals/check_numbers.py` recomputes every number below from committed raw files on every CI push (80 generations across 3 runs: 64 general and 16 networking). Full tables and raw files live in [`agy-2026-12-05`](evals/results/agy-2026-12-05/RESULTS.md), [`openrouter-2026-12-05`](evals/results/openrouter-2026-12-05/RESULTS.md), and [`networking-2026-12-05`](evals/results/networking-2026-12-05/RESULTS.md).

Chat replies across 8 Persian developer questions (`prompts/system-prompt.md` rule block as system prompt): 95.2%–98.8% fewer visible formatting defects and 53%–72% fewer words per reply.

| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | Visible defects | Reduction |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `gemini-4-carbon-low` | baseline | 8 | 465.6 | 25.5 | 1 | 105 | 37 | 67 | 210 | |
| `gemini-4-carbon-low` | skill | 8 | 217.0 | 11.4 | 0 | 0 | 0 | 10 | 10 | 95.2% |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | baseline | 8 | 489.8 | 42.5 | 5 | 255 | 59 | 113 | 432 | |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | skill | 8 | 135.9 | 11.5 | 0 | 5 | 0 | 0 | 5 | 98.8% |

Documents across 8 Persian writing tasks (`skills/simple-persian/SKILL.md` as system prompt): 68.2%–92.0% fewer linter violations per 100 words.

| Model | n | viol/100w (base->skill) | Reduction | Mean sent. len | Mean words | Output tok (base->skill) |
|---|---:|---|---|---:|---|---|
| `gemini-4-carbon-low` | 8/8 | 2.64 -> 0.21 | 92.0% | 19.4 -> 12.6 | 104.2 -> 116.6 | 260 -> 226 |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 8/8 | 2.86 -> 0.91 | 68.2% | 15.2 -> 11.2 | 117.9 -> 69.0 | 394 -> 946 |

### Networking domain (BGP, MPLS, EVPN, and runbooks)

We tested 8 Persian networking scenarios in [`evals/scenarios_networking.json`](evals/scenarios_networking.json) with `gemini-4-carbon-low` and [`networking.simple-persian.json`](examples/dictionaries/networking.simple-persian.json). Across 6 documents and runbooks, violations dropped 80.9% (`3.93 -> 0.75` per 100 words). An independent Paknevis pass cut total prose edits by 59.7% overall and 80.4% on replies ([`PAKNEVIS.md`](evals/results/networking-2026-12-05/paknevis/PAKNEVIS.md)).

| Suite | Metric (baseline -> skill) | Change | Notes |
|---|---|---|---|
| Documents (`n = 6/6`) | viol/100w: `3.93 -> 0.75` | `80.9%` fewer | `5` skill ZWNJ hits, `2` length warnings, words `165.3 -> 156.5`, sent. len `19.3 -> 15.3`, out tok `326 -> 308` |
| On-call replies (`n = 2/2`) | visible defects: `88 -> 5` | `94.3%` fewer | Words `814.5 -> 243.0`, sent. `36.5 -> 12.0`, bold `46 -> 0`, headers `11 -> 0`, bullets `31 -> 5`, em-dash `0 -> 0` |

Scope and caveats: `gemini-4-carbon-low` ran via `agy -p` (`--disable-slash-commands` from `/tmp`), and `nvidia/nemotron-3-ultra-550b-a55b:free` ran via the OpenRouter API. On `gemini-4-carbon-low`, the 10 general and 5 networking reply bullets are numbered step lists allowed by the reply rule. On `nvidia/nemotron-3-ultra-550b-a55b:free`, chat replies dropped from `1452` to `536` completion tokens (`44.7s` to `12.3s`), while documents spent more `reasoning_tokens` (`138` to `803`). Run `evals/run_api_bench.py` to test more models, or set `SIMPLE_PERSIAN_COMPACT=1` on `SessionStart` for the short summary prompt.

## The rules

Two registers live in [`skills/simple-persian/SKILL.md`](skills/simple-persian/SKILL.md). The full 53-rule catalog adapted to Persian software prose lives in [`rule-catalog.md`](skills/simple-persian/references/rule-catalog.md) for check mode and strict mode.

The reply, every Persian chat answer:

| Rule | What it removes |
|---|---|
| Prose by default: lists or tables only when content has that shape, no bold | Walls of formatting around simple answers |
| First sentence answers directly, max 25 words per sentence | Preamble and run-on chat explanations |
| No em-dashes (`—`) | Spliced half-thoughts |
| Define concept terms in a few words at first use | Undefined technical jargon |
| Standard written Persian, no openers or closers | Colloquialisms, `سوال خوبی است!`, `امیدوارم مفید بوده باشد` |

The document: Persian docs, READMEs, runbooks, error messages, release notes:

| Rule | What it removes |
|---|---|
| Max 20 words per instruction (`ـید`), 25 per description (default target) | Run-on translated sentences. Complex sentences trigger a warning. |
| Condition before command, separated with `،` | Trailing `... اگر خطا داد` that readers notice too late |
| Active voice, simple tenses (no `توسط` passive, no `گردید`) | Hidden actors and bureaucratic passives |
| Clear modals: keep `باید` and `می‌توانید`. Ban `بهتر است`, `توصیه می‌شود`, `لازم است`, `شاید` | Ambiguous directives (`ممکن است` stays valid in explicit environment risk) |
| Standard orthography (`ی`, `ک`, `،`, `؟`, ZWNJ like `می‌شود`, `فایل‌ها`) | Arabic `ي`/`ك`, Latin `,`/`?`, broken `می شود` |
| No colloquialisms, bureaucratic verbs (`می‌باشد`, `نمایید`), or Finglish (`چک کنید`, `کانفیگ`) | Spoken/office clutter and lazy Finglish verbs |
| One word = one meaning across the whole document, and max 3-noun ezafe chains | `پیکربندی`/`تنظیمات`/`کانفیگ` rotation and dense noun chains |
| State the fact, not its importance. No bold lead-ins or em-dashes | `به‌طور یکپارچه`, `شایان ذکر است`, `قدرتمند`, `نه تنها X، بلکه Y` |

Two modes exist. Plain mode (default) makes Persian technical writing clearer, more precise, and more natural without forcing identical sentence templates. Strict mode adds controlled Persian verb and connector rules from [`strict-vocabulary.md`](skills/simple-persian/references/strict-vocabulary.md) on request. The chat reply stays Plain in every mode.

## Linter and evaluations

`evals/sp_lint.py` is a zero-dependency Python linter for Persian documents and chat replies. The linter assigns one of two severity levels to each hit:

- `error`: mechanical defects including Arabic `ي`/`ك`, broken ZWNJ, colloquialisms, bureaucratic verbs, weak directives (`بهتر است`, `لازم است`), Finglish, semicolons, em-dashes, slop phrases, and project `preferred_terms`.
- `warning`: context-sensitive or structural guidance such as `sentence_over_limit` (20/25 words), `hedging` (`ممکن است`, `شاید`, `احتمالاً`), `trailing_condition`, and `synonym_rotation`.

Use `--gate` in CI to fail on errors only, or `--strict-gate` to fail on warnings as well.

```bash
python3 evals/sp_lint.py --self-test
python3 evals/sp_lint.py --type descriptive --detail --gate path/to/doc.md
python3 evals/sp_lint.py --type reply path/to/reply.txt
```

### Project overrides (`.simple-persian.json`)

Place a `.simple-persian.json` file in your project root to set domain terms and thresholds. `evals/sp_lint.py` (when linting files or via `--config`) and `src/hooks/lint_hook.py` load it automatically:

- `approved_terms`: technical terms (such as `BGP`, `Route Reflector`, `Next Hop`) counted as one word and exempt from slop or Finglish checks.
- `preferred_terms`: team term swaps (`{"دیتابیس": "پایگاه‌داده"}`). Single-word Persian keys also match common inflections (`ها`, `‌ها`, `های`, `ی`).
- `allow_words`, `limits`, and `severities` (`"error"`, `"warning"`, or `"off"`).

Sample domain presets live in [`examples/dictionaries/networking.simple-persian.json`](examples/dictionaries/networking.simple-persian.json) and [`examples/dictionaries/backend.simple-persian.json`](examples/dictionaries/backend.simple-persian.json).

### Validation boundary

| What to check | Best approach |
|---|---|
| Orthography, ZWNJ, and punctuation | Deterministic linter (`evals/sp_lint.py`) |
| Banned directives, slop phrases, and terminology overrides | Deterministic linter (`evals/sp_lint.py`) |
| Sentence length targets (20/25 words) | Deterministic linter warning + manual review |
| Technical accuracy and context-dependent uncertainty | LLM or context-aware technical review |
| Semantic clarity and natural Persian prose | Native-speaker blind evaluation (`evals/blind_eval.py`) |

Benchmark runners, extended multi-domain scenarios, and blind evaluation tools live in `evals/`:

- [`evals/run_api_bench.py`](evals/run_api_bench.py): runs doc and reply benchmarks via OpenRouter, OpenAI-compatible APIs, or `agy -p`. Supports `--scenarios-file` and `--lint-config`.
- [`evals/scenarios_extended.json`](evals/scenarios_extended.json): 16 scenarios across 8 domains (API docs, networking, installation, troubleshooting, error messages, incidents, explanations, chat).
- [`evals/scenarios_networking.json`](evals/scenarios_networking.json): 8 networking scenarios covering BGP, MPLS, EVPN, and troubleshooting runbooks ([`networking-2026-12-05`](evals/results/networking-2026-12-05/RESULTS.md)).
- [`evals/blind_eval.py`](evals/blind_eval.py): creates anonymized A/B packets (`prepare`) across 5 metrics (clarity, naturalness, accuracy, completeness, readability). Computes Wilson 95% CIs, paired deltas, kappa agreement, and `info_loss` rates (`score`).
- [`evals/check_numbers.py`](evals/check_numbers.py): checks every published benchmark metric against committed raw outputs.
- [`evals/run_bench.py`](evals/run_bench.py), [`evals/run_reply_bench.py`](evals/run_reply_bench.py), [`evals/score_text_dir.py`](evals/score_text_dir.py), [`evals/pressure-tests.md`](evals/pressure-tests.md): CLI runners and manual pressure checklists.

## FAQ

Does this make text ASD-STE100 certified? No. ASD-STE100 covers English only, and no tool guarantees formal compliance. Simple Persian adapts the structural clarity principles of ASD-STE100 to Persian technical writing.

Will Persian docs sound too stiff or robotic? They sound clear, direct, and unambiguous. Keep literary voice and persuasion for blogs and marketing pages.

Why not just prompt "write simply in Persian"? "Simply" is vague. Agents still emit bureaucratic verbs, colloquialisms, Arabic `ي`/`ك`, and 40-word sentences. Concrete rules and mechanical self-checks give agents an explicit spec.

## Contributing

Open an issue for questions, `evals/sp_lint.py` false positives (using the [linter feedback template](.github/ISSUE_TEMPLATE/linter-feedback.md)), or new Persian slop patterns. Before you open a pull request, run:

```bash
python3 evals/sp_lint.py --self-test
python3 evals/test_run_api_bench.py
python3 evals/test_blind_eval.py
python3 evals/check_numbers.py
node --test src/hooks/simple-persian-activate.test.js
python3 src/hooks/test_lint_hook.py
```

## Credits and license

This project draws inspiration from [AminBlg/SimpleEnglish](https://github.com/AminBlg/SimpleEnglish) and [ASD-STE100 Simplified Technical English](https://www.asd-ste100.org/). Simple Persian is independent, and neither ASD nor STEMG nor `AminBlg/SimpleEnglish` endorses it.

We publish this project under the [Apache License 2.0](LICENSE).
