# تاریخچهٔ تغییرات (Changelog)

[English Changelog (CHANGELOG.md)](CHANGELOG.md)

## 1.3.0، 2026-12-06

- اسکریپت `evals/sp_lint.py` با تابع `_strip_html` تگ‌ها، بلوک‌های کد و سبک HTML را با حفظ شمارهٔ خط حذف می‌کند.
- اسکریپت `evals/sp_lint.py` بررسی نیم‌فاصله و هٔ اضافه (`BROKEN_BE_ADV`، `BROKEN_JABEJAYI`، `BROKEN_HE_YE`) را افزود و بنچمارک‌ها دوباره نمره‌دهی شدند.
- ما ۱۶ خروجی ارزیابی پاکنویس و سند `PAKNEVIS.md` را در `evals/results/networking-2026-12-05/paknevis/` بایگانی کردیم.
- اسکریپت `evals/blind_eval.py` پنج معیار `clarity`، `naturalness`، `accuracy`، `completeness` و `readability` را اندازه‌گیری می‌کند.
- ما نتیجه‌های بنچمارک شبکه را به `README.md`، `README.fa.md` و `evals/check_numbers.py` افزودیم.
- ما `CHANGELOG.fa.md` را با بررسی خودکار در CI افزودیم و `CHANGELOG.md` و `README.md` را با ASD-STE100 بازنویسی کردیم.
- فایل‌های `SKILL.md`، `prompts/system-prompt.md` و `output-styles/simple-persian.md` تورفتگی کد، ترتیب گام‌ها، آیکون‌های HTML و اصطلاح‌های جاافتاده را حفظ می‌کنند.

## 1.2.0، 2026-12-05

- اسکریپت `evals/blind_eval.py` ویژگی `info_loss` و فهرست جفت‌های دارای افت اطلاعات در مهارت را افزود.
- اسکریپت `evals/blind_eval.py` بازهٔ اطمینان ۹۵ درصد ویلسون، بازهٔ اطمینان معیارها، کاپای کوهن، کاپای فلیس و تفاوت امتیاز داوران را محاسبه می‌کند.
- اسکریپت `evals/sp_lint.py` وندهای رایج فارسی (`ها`، `‌ها`، `های`، `ی`) را برای کلیدهای `preferred_terms` بدون تکرار خطا تشخیص می‌دهد.
- این انتشار بنچمارک شبکه برای BGP و MPLS و EVPN را در `evals/scenarios_networking.json` و ۱۶ خروجی را در `evals/results/networking-2026-12-05/` افزود.
- اسکریپت `evals/run_api_bench.py` پرچم `--lint-config` را برای نمره‌دهی با واژه‌نامهٔ پروژه پشتیبانی می‌کند.
- واژه‌نامهٔ `examples/dictionaries/networking.simple-persian.json` اصطلاح‌های EVPN و MPLS را پوشش می‌دهد.
- بازبینی تک‌گذره در `SKILL.md`، `prompts/system-prompt.md` و `output-styles/simple-persian.md` شمارش مکانیکی واژه را در استدلال مدل برداشت.
- hook آغاز نشست در `src/hooks/simple-persian-activate.js` حالت کوتاه `SIMPLE_PERSIAN_COMPACT=1` را پشتیبانی می‌کند.
- ما نمونهٔ ۶ (تغییر شبکه با هشدار شرطی واقعی) را به `examples/before-after.md` و `BACKLOG.md` را به `.gitignore` افزودیم.

## 1.1.0، 2026-12-05

- اسکریپت `evals/sp_lint.py` سطح‌های `error` و `warning` و پرچم `--strict-gate` را افزود.
- سطح `warning` تردید (`ممکن است`، `شاید`، `احتمالاً`)، طول جمله، شرط انتهای جمله و چرخش هم‌معنا را جدا کرد.
- فایل‌های `SKILL.md`، `rule-catalog.md`، `prompts/system-prompt.md` و `output-styles/simple-persian.md` هشدار محیطی را از توصیهٔ مبهم جدا کردند.
- اسکریپت `evals/sp_lint.py` و `src/hooks/lint_hook.py` فایل `.simple-persian.json` را به‌صورت خودکار می‌خوانند.
- ما دو واژه‌نامهٔ نمونه را در `examples/dictionaries/networking.simple-persian.json` و `examples/dictionaries/backend.simple-persian.json` گذاشتیم.
- ما ۶۴ خروجی بنچمارک را با `gemini-4-carbon-low` و `nvidia/nemotron-3-ultra-550b-a55b:free` در `evals/results/` همراه با `evals/check_numbers.py` ثبت کردیم.
- ما ۱۶ سناریو در ۸ دامنه (`evals/scenarios_extended.json`)، ارزیابی کور (`evals/blind_eval.py`) و `.github/ISSUE_TEMPLATE/linter-feedback.md` را افزودیم.

## 1.0.1، 2026-12-04

- ما باگ‌های `evals/sp_lint.py` را در حذف پیش‌آمد YAML، بریدن نشانی‌ها، مرتب‌سازی `evals/slop.tsv` و شمارهٔ خط فهرست‌ها اصلاح کردیم.
- اسکریپت `evals/score_text_dir.py` برای نمره‌دهی پوشه‌های متنی و عبارت `در جمع‌بندی` در `evals/slop.tsv` قرار گرفت.
- ما تناقض `در نتیجه` و `در جمع‌بندی` را در `SKILL.md` و فایل‌های راهنما برطرف کردیم.
- hook `Stop` در `src/hooks/lint_hook.py` فعل‌های اداری را در پاسخ‌های فارسی بررسی می‌کند.

## 1.0.0، 2026-11-19

- ما نخستین نسخهٔ Simple Persian (`VahidTa/SimplePersian`) را با الهام از `AminBlg/SimpleEnglish` و ASD-STE100 Issue 9 منتشر کردیم.
- ما مهارت `skills/simple-persian/SKILL.md` و چهار راهنمای مرجع را در `skills/simple-persian/references/` قرار دادیم.
- ما پرامپت مستقل (`prompts/system-prompt.md`)، سبک خروجی (`output-styles/simple-persian.md`) و نمونه‌های `examples/before-after.md` را آماده کردیم.
- افزونه‌های Claude Code و Codex با hookهای آگاه به زبان فارسی در `src/hooks/` کار می‌کنند.
- ما اسکریپت `evals/sp_lint.py`، فهرست `evals/slop.tsv`، سناریوهای آزمایش و اجراکننده‌های بنچمارک را در `evals/` قرار دادیم.
