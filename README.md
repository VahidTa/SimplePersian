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
  <a href="skills/simple-persian/SKILL.md"><img src="https://img.shields.io/badge/version-1.2.0-blue?style=flat" alt="version 1.2.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-lightgrey?style=flat" alt="Apache-2.0"></a>
</p>

[نسخهٔ فارسی (README.fa.md)](README.fa.md)

Works in agents that read the [Agent Skills standard](https://agentskills.io): Claude Code, Cursor, VS Code Copilot, OpenAI Codex, Gemini CLI, Goose, OpenCode, and others. Zero external dependencies, Apache-2.0.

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

Developers who write Persian docs still run English sessions most of the time. Simple Persian is scoped so it activates only when writing, rewriting, or replying in Persian and never forces English sessions into Persian. The Claude Code `PostToolUse` and `Stop` hooks also detect Persian characters before linting, so English-only Markdown files and English replies are skipped silently.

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

More rewrites in [`examples/before-after.md`](examples/before-after.md): READMEs, troubleshooting guides, error messages, incident reports, release notes, and network runbooks with domain dictionaries and conditional warnings.

## Benchmarks

Every number below is recomputed from the committed raw files by `python3 evals/check_numbers.py`, which CI runs on every push (64 generations total across 2 models: 32 baseline, 32 skill). Full tables and raw files: [`agy-2026-12-05`](evals/results/agy-2026-12-05/RESULTS.md) and [`openrouter-2026-12-05`](evals/results/openrouter-2026-12-05/RESULTS.md).

Chat replies across 8 Persian developer questions (`prompts/system-prompt.md` rule block as system prompt): **95.2%–98.8% fewer visible formatting defects** and **53%–72% fewer words** per reply.

| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | Visible defects | Reduction |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `gemini-4-carbon-low` | baseline | 8 | 465.6 | 25.5 | 1 | 105 | 37 | 67 | 210 | |
| `gemini-4-carbon-low` | skill | 8 | 217.0 | 11.4 | 0 | 0 | 0 | 10 | 10 | 95.2% |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | baseline | 8 | 489.8 | 42.5 | 5 | 255 | 59 | 113 | 432 | |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | skill | 8 | 135.9 | 11.5 | 0 | 5 | 0 | 0 | 5 | 98.8% |

Documents across 8 Persian writing tasks (`skills/simple-persian/SKILL.md` as system prompt): **77.9%–91.7% fewer linter violations per 100 words**.

| Model | n | viol/100w (base->skill) | Reduction | Mean sent. len | Mean words | Output tok (base->skill) |
|---|---:|---|---|---:|---|---|
| `gemini-4-carbon-low` | 8/8 | 2.52 -> 0.21 | 91.7% | 19.4 -> 12.6 | 104.2 -> 116.6 | 260 -> 226 |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 8/8 | 2.44 -> 0.54 | 77.9% | 15.2 -> 11.2 | 117.9 -> 69.0 | 394 -> 946 |

Scope and caveats: `gemini-4-carbon-low` ran via `agy -p` (`--disable-slash-commands`, from `/tmp`) and `nvidia/nemotron-3-ultra-550b-a55b:free` ran via the OpenRouter `/chat/completions` API. On `gemini-4-carbon-low`, the 10 remaining reply bullets are two 5-step numbered step lists (allowed by the reply rule, though `reader_check` still counts list items in `visible_total`). On `nvidia/nemotron-3-ultra-550b-a55b:free`, chat replies became faster and shorter (`1452` → `536` completion tokens, `44.7s` → `12.3s` mean latency), while document tasks spent more `reasoning_tokens` (`138` → `803`, pushing completion tokens `394` → `946`). Run `evals/run_api_bench.py` to test additional models, or set `SIMPLE_PERSIAN_COMPACT=1` on the `SessionStart` hook to inject the concise ~80-token summary block instead of the full rule block.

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
| Max 20 words per instruction (`ـید`), 25 per description (default target) | Run-on translated sentences; longer complex sentences trigger a warning |
| Condition before command, separated with `،` | Trailing `... اگر خطا داد` that readers notice too late |
| Active voice, simple tenses (no `توسط` passive, no `گردید`) | Hidden actors and bureaucratic passives |
| Clear modals: keep `باید` and `می‌توانید`; ban `بهتر است`, `توصیه می‌شود`, `لازم است`, `شاید` | Ambiguous directives (allow `ممکن است` in explicit environment-dependent risk) |
| Standard orthography (`ی`, `ک`, `،`, `؟`, ZWNJ like `می‌شود`, `فایل‌ها`) | Arabic `ي`/`ك`, Latin `,`/`?`, broken `می شود` |
| No colloquialisms, bureaucratic verbs (`می‌باشد`, `نمایید`), or Finglish (`چک کنید`, `کانفیگ`) | Spoken/office clutter and lazy Finglish verbs |
| One word = one meaning across the whole document, and max 3-noun ezafe chains | `پیکربندی`/`تنظیمات`/`کانفیگ` rotation and dense noun chains |
| State the fact, not its importance. No bold lead-ins or em-dashes | `به‌طور یکپارچه`, `شایان ذکر است`, `قدرتمند`, `نه تنها X، بلکه Y` |

Two modes. Plain, the default, aims to make Persian technical writing clearer, more precise, and more natural rather than forcing every technically correct sentence into one rigid structure. Strict is the opt-in restricted mode that adds the controlled Persian verb and connector discipline from [`strict-vocabulary.md`](skills/simple-persian/references/strict-vocabulary.md) when you ask for strict mode, controlled Persian, STE, ASD-STE100, or compliance. The chat reply stays Plain in every mode.

## Linter and evaluations

`evals/sp_lint.py` is a zero-dependency Python linter for Persian documents and chat replies. Hits are split into two severities:

- `error`: mechanical defects such as Arabic `ي`/`ك`, broken ZWNJ, colloquialisms, bureaucratic verbs, weak directive modals (`بهتر است`, `لازم است`), Finglish, semicolons, em-dashes, slop phrases, and project `preferred_terms`.
- `warning`: context-sensitive or structural guidance such as `sentence_over_limit` (20/25 words), `hedging` (`ممکن است`, `شاید`, `احتمالاً`), `trailing_condition`, and `synonym_rotation`.

Use `--gate` in CI to fail on errors only, or `--strict-gate` to fail on warnings as well.

```bash
python3 evals/sp_lint.py --self-test
python3 evals/sp_lint.py --type descriptive --detail --gate path/to/doc.md
python3 evals/sp_lint.py --type reply path/to/reply.txt
```

### Project overrides (`.simple-persian.json`)

Place a `.simple-persian.json` file in your project root (loaded automatically when linting files, by `src/hooks/lint_hook.py`, or via `--config`) to define domain terminology and thresholds:

- `approved_terms`: technical terms (such as `BGP`, `Route Reflector`, `Next Hop`) treated as single words and exempt from slop/Finglish checks.
- `preferred_terms`: team term swaps (`{"دیتابیس": "پایگاه‌داده"}`). Single-word Persian keys also match common inflections (`ها`, `‌ها`, `های`, `ی`).
- `allow_words`, `limits`, and `severities` (`"error"`, `"warning"`, or `"off"`).

Sample domain presets live in [`examples/dictionaries/networking.simple-persian.json`](examples/dictionaries/networking.simple-persian.json) and [`examples/dictionaries/backend.simple-persian.json`](examples/dictionaries/backend.simple-persian.json).

### Validation boundary

| What is checked | Best approach |
|---|---|
| Orthography, ZWNJ, and punctuation | Deterministic linter (`evals/sp_lint.py`) |
| Banned directives, slop phrases, and terminology overrides | Deterministic linter (`evals/sp_lint.py`) |
| Sentence length targets (20/25 words) | Deterministic linter warning + manual review |
| Technical accuracy and context-dependent uncertainty | LLM / context-aware technical review |
| Semantic clarity and natural Persian prose | Native-speaker blind evaluation (`evals/blind_eval.py`) |

Benchmark runners, expanded multi-domain scenarios, and blind human evaluation live in `evals/`:

- [`evals/run_api_bench.py`](evals/run_api_bench.py): runs document and reply benchmarks across OpenRouter, OpenAI-compatible APIs, or `agy -p` (`--scenarios-file evals/scenarios_extended.json` runs the 16-scenario suite).
- [`evals/scenarios_extended.json`](evals/scenarios_extended.json): 16 scenarios across 8 domains (API docs, network engineering, installation, troubleshooting, error messages, incident reports, technical explanations, and conversational Persian).
- [`evals/blind_eval.py`](evals/blind_eval.py): generates anonymized blind A/B worksheets (`prepare`) and unblinds multi-reviewer scores (`score`) with Wilson 95% CIs, paired criterion deltas, Cohen's/Fleiss' kappa agreement, and `info_loss` flags.
- [`evals/check_numbers.py`](evals/check_numbers.py): verifies every committed benchmark metric against raw outputs.
- [`evals/run_bench.py`](evals/run_bench.py), [`evals/run_reply_bench.py`](evals/run_reply_bench.py), [`evals/score_text_dir.py`](evals/score_text_dir.py), [`evals/pressure-tests.md`](evals/pressure-tests.md): scenario runners and manual pressure checklists.

## FAQ

Does this make text ASD-STE100 certified? No. ASD-STE100 covers English only, and no tool guarantees formal compliance. Simple Persian adapts the structural clarity principles of ASD-STE100 to Persian technical writing.

Will Persian docs sound too stiff or robotic? They sound clear, direct, and unambiguous. Keep literary voice and persuasion for blogs and marketing pages.

Why not just prompt "write simply in Persian"? "Simply" is vague. Agents still emit bureaucratic verbs, colloquialisms, Arabic `ي`/`ك`, and 40-word sentences. Concrete rules and mechanical self-checks give agents an explicit spec.

## Contributing

Open an issue for questions, false positives/false negatives in `evals/sp_lint.py` (see the [linter feedback template](.github/ISSUE_TEMPLATE/linter-feedback.md)), or new Persian slop patterns. Before opening a pull request, run:

```bash
python3 evals/sp_lint.py --self-test
python3 evals/test_run_api_bench.py
python3 evals/test_blind_eval.py
python3 evals/check_numbers.py
node --test src/hooks/simple-persian-activate.test.js
python3 src/hooks/test_lint_hook.py
```

## Credits and license

Inspired by [AminBlg/SimpleEnglish](https://github.com/AminBlg/SimpleEnglish) and the structural discipline of [ASD-STE100 Simplified Technical English](https://www.asd-ste100.org/). This is an independent project and is not affiliated with or endorsed by ASD, STEMG, or `AminBlg/SimpleEnglish`.

Licensed under the [Apache License 2.0](LICENSE).
