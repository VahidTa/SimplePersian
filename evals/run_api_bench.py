#!/usr/bin/env python3
"""OpenRouter / OpenAI-compatible benchmark runner for Simple Persian.

Runs the 8 Persian document scenarios (`evals/scenarios.json`) and/or the
8 Persian chat reply scenarios (`evals/reply_scenarios.json`) against any
OpenAI-compatible `/chat/completions` endpoint (OpenRouter by default when
OPENROUTER_API_KEY is set).

Usage:
  OPENROUTER_API_KEY=... python3 evals/run_api_bench.py --smoke
  OPENROUTER_API_KEY=... python3 evals/run_api_bench.py --models openai/gpt-4.1-mini,google/gemini-2.5-flash
  python3 evals/run_api_bench.py --report-only --out evals/results/api-run
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import sp_lint  # noqa: E402

DEFAULT_MODELS = [
    "openai/gpt-4.1-mini",
    "google/gemini-2.5-flash",
    "anthropic/claude-sonnet-4.5",
]
DEFAULT_SKILL = ROOT / "skills" / "simple-persian" / "SKILL.md"
DEFAULT_REPLY_PROMPT = ROOT / "prompts" / "system-prompt.md"
DEFAULT_OUT = HERE / "results" / "api-run"
CONDITIONS = ("baseline", "skill")

WB_L = sp_lint.WB_L
WB_R = sp_lint.WB_R
OPENER = re.compile(
    rf"^\s*[\W_]*{WB_L}(?:سوال\s+(?:بسیار\s+)?(?:خوبی|عالی|بجایی)(?:\s+است)?|حتماً|حتما|البته(?=[,،!:])|کاملاً\s+درست\s+می‌گویید|با\s+کمال\s+میل|خوشحال\s+می‌شوم){WB_R}"
)
CLOSER = re.compile(
    rf"{WB_L}(?:امیدوارم.*?(?:مفید|کمکتان|کمک\s+کرده)|اگر\s+سوال\s+دیگری\s+دارید|در\s+صورت\s+نیاز\s+به\s+راهنمایی|موفق\s+باشید){WB_R}"
)


def safe_model_name(model):
    """Sanitize model slug for filenames while preserving readability."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def strip_frontmatter(text):
    """Remove leading YAML frontmatter block if present."""
    return re.sub(r"\A---\r?\n[\s\S]*?\r?\n---\r?\n?", "", text)


def fenced_rule_block(text):
    """Extract the condensed rule block between --- fences in prompts/system-prompt.md."""
    body = strip_frontmatter(text)
    fence = re.compile(r"^---[ \t]*\r?$", re.M)
    m1 = fence.search(body)
    if not m1:
        return body.strip()
    rest = body[m1.end() :]
    m2 = fence.search(rest)
    return (rest[: m2.start()] if m2 else rest).strip()


def resolve_endpoint(base_url_arg=None):
    """Pick API key and base URL, preferring OpenRouter when OPENROUTER_API_KEY is set."""
    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if openrouter_key:
        key = openrouter_key
        default_url = os.environ.get("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1"
    elif openai_key:
        key = openai_key
        default_url = os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    else:
        key = ""
        default_url = os.environ.get("OPENROUTER_BASE_URL") or os.environ.get("OPENAI_BASE_URL") or "https://openrouter.ai/api/v1"
    base_url = (base_url_arg or default_url).rstrip("/")
    return key, base_url


def extract_content(data):
    """Extract assistant text from an OpenAI-compatible chat/completions JSON response."""
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"API response missing choices: {json.dumps(data, ensure_ascii=False)[:300]}")
    choice = choices[0]
    msg = choice.get("message") or {}
    content = msg.get("content")
    text = None
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        text = "".join(parts)
    else:
        finish = choice.get("finish_reason")
        has_reasoning = bool(msg.get("reasoning") or msg.get("reasoning_content"))
        raise RuntimeError(
            f"Empty/null message content (type={type(content).__name__}, "
            f"finish_reason={finish!r}, has_reasoning={has_reasoning})"
        )
    if not text.strip():
        finish = choice.get("finish_reason")
        has_reasoning = bool(msg.get("reasoning") or msg.get("reasoning_content"))
        raise RuntimeError(
            f"Blank message content (finish_reason={finish!r}, has_reasoning={has_reasoning})"
        )
    return text


def list_free_models(base_url, timeout=30):
    """Fetch {base_url}/models and return sorted model IDs ending in :free."""
    url = f"{base_url.rstrip('/')}/models"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = [m["id"] for m in (data.get("data") or []) if isinstance(m, dict) and str(m.get("id", "")).endswith(":free")]
    return sorted(models)


class FatalAPIError(RuntimeError):
    """Non-retryable auth, billing, or permission error."""


def call_api(messages, model, api_key, base_url, timeout=180, temperature=None, max_tokens=None):
    """Call an OpenAI-compatible /chat/completions endpoint with retry on transient errors."""
    if not api_key:
        raise RuntimeError("Missing API key: set OPENROUTER_API_KEY or OPENAI_API_KEY.")
    url = f"{base_url.rstrip('/')}/chat/completions"
    payload = {"model": model, "messages": messages}
    if temperature is not None:
        payload["temperature"] = temperature
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if "openrouter.ai" in base_url:
        headers["HTTP-Referer"] = "https://github.com/VahidTa/SimplePersian"
        headers["X-Title"] = "SimplePersian Benchmark"

    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    backoffs = (2, 4, 8)
    last_err = None

    for attempt in range(len(backoffs) + 1):
        req = urllib.request.Request(url, data=body_bytes, headers=headers, method="POST")
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            if "error" in data and not data.get("choices"):
                raise RuntimeError(f"API error: {str(data['error'])[:300]}")
            usage = data.get("usage") or {}
            details = usage.get("completion_tokens_details") or {}
            return {
                "text": extract_content(data),
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "reasoning_tokens": details.get("reasoning_tokens"),
                "total_tokens": usage.get("total_tokens"),
                "cost": usage.get("cost"),
                "duration_ms": int(1000 * (time.time() - t0)),
            }
        except urllib.error.HTTPError as err:
            err_body = err.read().decode("utf-8", errors="replace")[:300]
            msg = f"HTTP {err.code} from {model}: {err_body}"
            if err.code in (401, 402, 403):
                raise FatalAPIError(msg)
            last_err = RuntimeError(msg)
            if err.code in (429, 500, 502, 503, 504) and attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            raise last_err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_err = RuntimeError(f"Request failed for {model}: {err}")
            if attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            raise last_err
    raise last_err


def call_agy(messages, model, timeout=300):
    """Run one prompt through `agy -p` from /tmp so workspace skills are not auto-loaded."""
    if len(messages) == 1:
        prompt = messages[0]["content"]
    else:
        prompt = (
            "Follow these Persian writing instructions exactly, including the self-check step:\n\n"
            + messages[0]["content"]
            + "\n\n---\n\nTask: "
            + messages[-1]["content"]
            + "\n\nDo not call any tools. Return only the final Persian response text, with no rule commentary."
        )
    cmd = ["agy", "-p", prompt, "--model", model, "--output-format", "json", "--disable-slash-commands"]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd="/tmp")
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:300]
        raise RuntimeError(f"agy failed for {model} (exit {proc.returncode}): {detail}")
    raw_out = proc.stdout.strip()
    try:
        data = json.loads(raw_out)
    except json.JSONDecodeError:
        last_line = raw_out.splitlines()[-1] if raw_out else ""
        data = json.loads(last_line)
    if data.get("status") != "SUCCESS":
        raise RuntimeError(f"agy non-success for {model}: {json.dumps(data, ensure_ascii=False)[:300]}")
    text = str(data.get("response") or "")
    if not text.strip():
        raise RuntimeError(f"agy returned empty response for {model}")
    usage = data.get("usage") or {}
    dur = data.get("duration_seconds")
    return {
        "text": text,
        "prompt_tokens": usage.get("input_tokens"),
        "completion_tokens": usage.get("output_tokens"),
        "reasoning_tokens": usage.get("thinking_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "cost": None,
        "duration_ms": int(1000 * dur) if dur is not None else int(1000 * (time.time() - t0)),
    }


def build_messages(prompt_text, condition, system_prompt):
    if condition == "baseline":
        return [{"role": "user", "content": prompt_text}]
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt_text},
    ]


def score_reply(text):
    r = sp_lint.reader_check(text)
    norm_text = sp_lint.normalize_persian(text)
    prose = sp_lint.strip_code(text)
    viol = sp_lint.lint(prose, "descriptive")["violations"]
    out = dict(r["counts"])
    out.update(
        words=r["words"],
        visible_total=r["visible_total"],
        opener=bool(OPENER.search(norm_text)),
        closer=bool(CLOSER.search(norm_text)),
        slop_word=viol["slop_word"],
        bureaucratic_verb=viol["bureaucratic_verb"],
        viol_per_100w=sp_lint.lint(prose, "descriptive")["violations_per_100w"],
    )
    return out


def _run_suite(suite_name, models, scenarios, runs, out_dir, system_prompt, api_key, base_url, args, lint_config=None):
    raw_dir = out_dir / "raw" / suite_name
    todo = [
        (m, c, sc, r_idx)
        for m in models
        for r_idx in range(1, runs + 1)
        for c in CONDITIONS
        for sc in scenarios
    ]
    succeeded = 0
    last_err = None
    for i, (model, cond, sc, r_idx) in enumerate(todo, 1):
        out = raw_dir / f"{safe_model_name(model)}__{cond}__{sc['id']}__r{r_idx}.json"
        if out.exists():
            succeeded += 1
            continue
        print(f"[{suite_name} {i}/{len(todo)}] {model} {cond} {sc['id']} r{r_idx}", flush=True)
        msgs = build_messages(sc["prompt"], cond, system_prompt)
        try:
            if getattr(args, "backend", "api") == "agy":
                res = call_agy(msgs, model=model, timeout=args.timeout)
            else:
                res = call_api(
                    msgs,
                    model=model,
                    api_key=api_key,
                    base_url=base_url,
                    timeout=args.timeout,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                )
        except FatalAPIError:
            raise
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"  FAILED: {exc}", file=sys.stderr, flush=True)
            continue
        res.update(suite=suite_name, model=model, condition=cond, scenario=sc["id"], run=r_idx)
        if suite_name == "docs":
            res["type"] = sc["type"]
            res["lint"] = sp_lint.lint(res["text"], sc["type"], config=lint_config)
        else:
            res["score"] = score_reply(res["text"])
        raw_dir.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        succeeded += 1
        if args.delay > 0:
            time.sleep(args.delay)
    return succeeded, last_err


def run_docs_suite(models, scenarios, runs, out_dir, system_prompt, api_key, base_url, args, lint_config=None):
    return _run_suite("docs", models, scenarios, runs, out_dir, system_prompt, api_key, base_url, args, lint_config=lint_config)


def run_replies_suite(models, scenarios, runs, out_dir, system_prompt, api_key, base_url, args):
    return _run_suite("replies", models, scenarios, runs, out_dir, system_prompt, api_key, base_url, args)


def _ordered_models(found_models, preferred_models):
    pref = list(preferred_models or [])
    return sorted(found_models, key=lambda m: (pref.index(m) if m in pref else len(pref), m))


def aggregate_and_report(out_dir, doc_scenarios, preferred_models=None, lint_config=None, lint_config_label=None):
    """Re-score raw outputs with current sp_lint and write results.json + RESULTS.md."""
    scen_types = {s["id"]: s["type"] for s in doc_scenarios}
    docs_dir = out_dir / "raw" / "docs"
    replies_dir = out_dir / "raw" / "replies"

    doc_rows = []
    if docs_dir.exists():
        for p in sorted(docs_dir.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            sc_type = d.get("type") or scen_types.get(d.get("scenario"), "descriptive")
            d["lint"] = sp_lint.lint(d["text"], sc_type, config=lint_config)
            doc_rows.append(d)

    reply_rows = []
    if replies_dir.exists():
        for p in sorted(replies_dir.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            d["score"] = score_reply(d["text"])
            reply_rows.append(d)

    # Aggregate docs
    doc_by_model = {}
    cat_totals = {c: {cat: 0 for cat in sp_lint.ALL_CATEGORIES} for c in CONDITIONS}
    for r in doc_rows:
        m = doc_by_model.setdefault(r["model"], {c: [] for c in CONDITIONS})
        cond = r["condition"]
        if cond in m:
            m[cond].append(r)
            for cat, val in r["lint"]["violations"].items():
                cat_totals[cond][cat] += val

    doc_table = []
    for model in _ordered_models(doc_by_model.keys(), preferred_models):
        row = {"model": model}
        for cond in CONDITIONS:
            runs = doc_by_model[model][cond]
            if not runs:
                continue
            total_words = sum(r["lint"]["words"] for r in runs)
            total_viol = sum(r["lint"]["violations_total"] for r in runs)
            row[f"{cond}_viol_per_100w"] = round(100.0 * total_viol / max(1, total_words), 2)
            row[f"{cond}_mean_sentence"] = round(sum(r["lint"]["mean_sentence_words"] for r in runs) / len(runs), 1)
            row[f"{cond}_mean_words"] = round(total_words / len(runs), 1)
            row[f"{cond}_output_tokens"] = round(sum((r.get("completion_tokens") or 0) for r in runs) / len(runs))
            row[f"{cond}_reasoning_tokens"] = round(sum((r.get("reasoning_tokens") or 0) for r in runs) / len(runs))
            row[f"{cond}_n"] = len(runs)
        b, s = row.get("baseline_viol_per_100w"), row.get("skill_viol_per_100w")
        if b:
            row["reduction_pct"] = round(100.0 * (b - s) / b, 1)
        doc_table.append(row)

    max_reasoning_tokens = max(
        (r.get("reasoning_tokens") or 0 for r in doc_rows + reply_rows),
        default=0,
    )

    # Aggregate replies
    rep_by_model = {}
    for r in reply_rows:
        m = rep_by_model.setdefault(r["model"], {c: [] for c in CONDITIONS})
        if r["condition"] in m:
            m[r["condition"]].append(r)

    reply_table = []
    reply_models = []
    for model in _ordered_models(rep_by_model.keys(), preferred_models):
        vis_by_cond = {}
        for cond in CONDITIONS:
            rs = rep_by_model[model][cond]
            if not rs:
                continue
            n = len(rs)
            vis = sum(x["score"]["visible_total"] for x in rs)
            vis_by_cond[cond] = vis
            reply_table.append(
                {
                    "model": model,
                    "condition": cond,
                    "n": n,
                    "words": round(sum(x["score"]["words"] for x in rs) / n, 1),
                    "sentences": round(sum(x["score"]["sentences"] for x in rs) / n, 1),
                    "em_dash": sum(x["score"]["em_dash"] for x in rs),
                    "bold_spans": sum(x["score"]["bold_spans"] for x in rs),
                    "headers": sum(x["score"]["headers"] for x in rs),
                    "bullets": sum(x["score"]["bullets"] for x in rs),
                    "colloquial": sum(x["score"]["colloquial"] for x in rs),
                    "bureaucratic": sum(x["score"]["bureaucratic_verb"] for x in rs),
                    "slop": sum(x["score"]["slop_word"] for x in rs),
                    "openers": sum(1 for x in rs if x["score"]["opener"]),
                    "closers": sum(1 for x in rs if x["score"]["closer"]),
                    "visible_total": vis,
                }
            )
        if "baseline" in vis_by_cond and "skill" in vis_by_cond and vis_by_cond["baseline"] > 0:
            red_pct = round(100.0 * (vis_by_cond["baseline"] - vis_by_cond["skill"]) / vis_by_cond["baseline"], 1)
            reply_models.append(
                {
                    "model": model,
                    "baseline_visible_total": vis_by_cond["baseline"],
                    "skill_visible_total": vis_by_cond["skill"],
                    "visible_reduction_pct": red_pct,
                }
            )

    summary = {
        "generated": time.strftime("%Y-%m-%d"),
        "docs": {
            "runs": len(doc_rows),
            "max_reasoning_tokens": max_reasoning_tokens,
            "models": doc_table,
            "categories": cat_totals,
        },
        "replies": {"runs": len(reply_rows), "models": reply_models, "rows": reply_table},
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["# Simple Persian API Benchmark Results", ""]
    if doc_table:
        ok = [r for r in doc_table if "reduction_pct" in r]
        if ok:
            avg = round(sum(r["reduction_pct"] for r in ok) / len(ok), 1)
            lines.append(f"## Documents ({len(doc_rows)} generations, average {avg}% fewer violations/100w)")
        else:
            lines.append(f"## Documents ({len(doc_rows)} generations)")
        lines += [
            "",
            "| Model | n (base/skill) | Baseline viol/100w | Skill viol/100w | Reduction | Sent. len (base->skill) | Mean words (base->skill) | Output tok (base->skill) | Reasoning tok (base->skill) |",
            "|---|---|---:|---:|---:|---|---|---|---|",
        ]
        for r in doc_table:
            b_n = r.get("baseline_n", 0)
            s_n = r.get("skill_n", 0)
            b_v = r.get("baseline_viol_per_100w", "-")
            s_v = r.get("skill_viol_per_100w", "-")
            red = f"{r['reduction_pct']}%" if "reduction_pct" in r else "-"
            b_sl = r.get("baseline_mean_sentence", "-")
            s_sl = r.get("skill_mean_sentence", "-")
            b_mw = r.get("baseline_mean_words", "-")
            s_mw = r.get("skill_mean_words", "-")
            b_tok = r.get("baseline_output_tokens", "-")
            s_tok = r.get("skill_output_tokens", "-")
            b_rt = r.get("baseline_reasoning_tokens", "-")
            s_rt = r.get("skill_reasoning_tokens", "-")
            lines.append(
                f"| {r['model']} | {b_n}/{s_n} | {b_v} | {s_v} | {red} | {b_sl} -> {s_sl} | {b_mw} -> {s_mw} | {b_tok} -> {s_tok} | {b_rt} -> {s_rt} |"
            )

        lines += [
            "",
            "### Document violations by category (pooled across runs)",
            "",
            "| Category | Baseline | Skill |",
            "|---|---:|---:|",
        ]
        for cat in sp_lint.ALL_CATEGORIES:
            bv = cat_totals["baseline"][cat]
            sv = cat_totals["skill"][cat]
            if bv or sv:
                lines.append(f"| {cat} | {bv} | {sv} |")
        lines.append("")

    if reply_table:
        if reply_models:
            avg_vis = round(sum(m["visible_reduction_pct"] for m in reply_models) / len(reply_models), 1)
            lines.append(f"## Chat Replies ({len(reply_rows)} generations, average {avg_vis}% fewer visible formatting defects)")
        else:
            lines.append(f"## Chat Replies ({len(reply_rows)} generations)")
        lines += [
            "",
            "| Model | Condition | n | Words | Sent. | em-dash | bold | headers | bullets | colloquial | bureaucratic | slop | openers | closers | Visible defects |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in reply_table:
            lines.append(
                f"| {r['model']} | {r['condition']} | {r['n']} | {r['words']} | {r['sentences']} | "
                f"{r['em_dash']} | {r['bold_spans']} | {r['headers']} | {r['bullets']} | "
                f"{r['colloquial']} | {r['bureaucratic']} | {r['slop']} | {r['openers']} | {r['closers']} | {r['visible_total']} |"
            )
        lines.append("")

    if doc_table or reply_table:
        try:
            out_label = str(out_dir.resolve().relative_to(ROOT.resolve()))
        except ValueError:
            out_label = str(out_dir)
        lines += [
            "## Method notes",
            "",
            "- `evals/sp_lint.py` is a regex pass, not a morphological grammar parser.",
            "- `Output tok` (`completion_tokens`) includes `reasoning_tokens` on reasoning models (`max_reasoning_tokens`: "
            + f"{max_reasoning_tokens}). Mean prose word counts are reported separately.",
        ]
        if lint_config_label:
            lines.append(f"- Linted with project override config: `{lint_config_label}`.")
        lines += [
            f"- Reproduce or extend with additional models: `python3 evals/run_api_bench.py --out {out_label}`.",
            f"- Re-score raw files offline: `python3 evals/run_api_bench.py --report-only --out {out_label}`.",
            "",
        ]
    else:
        lines.append("No raw files found.")

    md_text = "\n".join(lines).rstrip() + "\n"
    (out_dir / "RESULTS.md").write_text(md_text, encoding="utf-8")
    return summary, md_text


def load_scenarios(scenarios_file=None, reply_scenarios_file=None):
    """Load doc and reply scenarios, splitting mixed scenario files by `type`."""
    doc_path = pathlib.Path(scenarios_file) if scenarios_file else (HERE / "scenarios.json")
    raw_docs = json.loads(doc_path.read_text(encoding="utf-8"))
    if reply_scenarios_file:
        doc_scenarios = [s for s in raw_docs if s.get("type") != "reply"]
        reply_scenarios = json.loads(pathlib.Path(reply_scenarios_file).read_text(encoding="utf-8"))
    else:
        has_mixed = any(s.get("type") == "reply" for s in raw_docs)
        if has_mixed:
            doc_scenarios = [s for s in raw_docs if s.get("type") != "reply"]
            reply_scenarios = [s for s in raw_docs if s.get("type") == "reply"]
        else:
            doc_scenarios = raw_docs
            reply_scenarios = json.loads((HERE / "reply_scenarios.json").read_text(encoding="utf-8"))
    return doc_scenarios, reply_scenarios


def main():
    ap = argparse.ArgumentParser(description="Benchmark Simple Persian via OpenRouter or OpenAI-compatible API.")
    ap.add_argument("--backend", choices=("api", "agy"), default="api", help="Generation backend (default: api)")
    ap.add_argument("--suite", choices=("docs", "replies", "both"), default="both")
    ap.add_argument(
        "--models",
        default=",".join(DEFAULT_MODELS),
        help="Comma-separated model IDs (default: %(default)s)",
    )
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="Output directory (default: %(default)s)")
    ap.add_argument("--runs", type=int, default=1, help="Repetitions per scenario (default: 1)")
    ap.add_argument("--smoke", action="store_true", help="Run 1st model x first 2 scenarios only")
    ap.add_argument("--check", action="store_true", help="Test API key and first model with a single tiny request")
    ap.add_argument("--list-free", action="store_true", help="List active :free models from the API endpoint")
    ap.add_argument("--report-only", action="store_true", help="Re-score raw files and rebuild RESULTS.md only")
    ap.add_argument("--base-url", default=None, help="Override API base URL")
    ap.add_argument("--scenarios-file", default=None, help="Override scenarios JSON (supports mixed scenarios_extended.json)")
    ap.add_argument("--reply-scenarios-file", default=None, help="Override reply scenarios JSON")
    ap.add_argument("--lint-config", default=None, help="Optional .simple-persian.json config for scoring docs")
    ap.add_argument("--skill-file", default=str(DEFAULT_SKILL), help="System prompt file for docs suite")
    ap.add_argument("--reply-prompt-file", default=str(DEFAULT_REPLY_PROMPT), help="System prompt file for replies suite")
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--max-tokens", type=int, default=None)
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds to wait between API calls")
    ap.add_argument("--timeout", type=int, default=180, help="HTTP request timeout in seconds")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out)
    doc_scenarios, reply_scenarios = load_scenarios(args.scenarios_file, args.reply_scenarios_file)
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    lint_config = None
    if args.lint_config:
        try:
            lint_config = sp_lint.load_config(args.lint_config)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            sys.exit(f"Invalid --lint-config {args.lint_config}: {exc}")

    if args.list_free:
        _, base_url = resolve_endpoint(args.base_url)
        try:
            free_models = list_free_models(base_url, timeout=args.timeout)
        except Exception as exc:  # noqa: BLE001
            sys.exit(f"Failed to list models from {base_url}: {exc}")
        if not free_models:
            print(f"No :free models listed at {base_url}/models")
        else:
            print("\n".join(free_models))
        return

    if args.check:
        if args.backend == "agy":
            api_key, base_url = "", ""
        else:
            api_key, base_url = resolve_endpoint(args.base_url)
            if not api_key:
                sys.exit("Missing API key. Export OPENROUTER_API_KEY (or OPENAI_API_KEY) and re-run.")
        try:
            check_msgs = [{"role": "user", "content": "در یک جملهٔ کوتاه به فارسی سلام کن."}]
            if args.backend == "agy":
                res = call_agy(check_msgs, model=models[0], timeout=args.timeout)
            else:
                res = call_api(
                    check_msgs,
                    model=models[0],
                    api_key=api_key,
                    base_url=base_url,
                    timeout=args.timeout,
                    max_tokens=args.max_tokens,
                )
        except Exception as exc:  # noqa: BLE001
            sys.exit(f"Check failed: {exc}")
        preview = res["text"].strip().replace("\n", " ")[:80]
        print(f"OK: {models[0]} responded ({res['duration_ms']}ms): {preview}")
        return

    if not args.report_only:
        if args.backend == "agy":
            api_key, base_url = "", ""
        else:
            api_key, base_url = resolve_endpoint(args.base_url)
            if not api_key:
                sys.exit("Missing API key. Export OPENROUTER_API_KEY (or OPENAI_API_KEY) and re-run.")
        run_models = models[:1] if args.smoke else models
        d_scen = doc_scenarios[:2] if args.smoke else doc_scenarios
        r_scen = reply_scenarios[:2] if args.smoke else reply_scenarios

        total_ok = 0
        last_err = None
        try:
            if args.suite in ("docs", "both"):
                doc_sys = strip_frontmatter(pathlib.Path(args.skill_file).read_text(encoding="utf-8")).strip()
                ok, err = run_docs_suite(
                    run_models, d_scen, args.runs, out_dir, doc_sys, api_key, base_url, args, lint_config=lint_config
                )
                total_ok += ok
                last_err = err or last_err
            if args.suite in ("replies", "both"):
                rep_sys = fenced_rule_block(pathlib.Path(args.reply_prompt_file).read_text(encoding="utf-8"))
                ok, err = run_replies_suite(run_models, r_scen, args.runs, out_dir, rep_sys, api_key, base_url, args)
                total_ok += ok
                last_err = err or last_err
        except FatalAPIError as exc:
            sys.exit(f"Aborted: {exc}")
        if total_ok == 0 and last_err is not None:
            sys.exit(f"All API calls failed. Last error: {last_err}")

    _, md_text = aggregate_and_report(
        out_dir, doc_scenarios, preferred_models=models, lint_config=lint_config, lint_config_label=args.lint_config
    )
    print("\n" + md_text)


if __name__ == "__main__":
    main()
