#!/usr/bin/env python3
"""Prepare and score blind A/B native-speaker evaluations for Simple Persian.

Reads paired baseline/skill outputs under a benchmark directory (`raw/docs`
and/or `raw/replies`), randomizes A/B placement with zero condition or model
leakage, generates a Persian/English native-speaker review packet, and unblinds
reviewer scores once completed.

Usage:
  python3 evals/blind_eval.py prepare --results-dir evals/results/agy-2026-12-05 --out evals/blind-packet
  python3 evals/blind_eval.py score --key evals/blind-packet/blind_key.json --scores reviewer1.json
"""
import argparse
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
CRITERIA = ("clarity", "accuracy", "natural_persian")


def load_scenario_index(extra_files=None):
    """Build {scenario_id: {prompt, domain, type}} from scenario files."""
    index = {}
    files = [
        HERE / "scenarios.json",
        HERE / "reply_scenarios.json",
        HERE / "scenarios_extended.json",
    ]
    if extra_files:
        files.extend(pathlib.Path(p) for p in extra_files)
    for path in files:
        if not path.is_file():
            continue
        for item in json.loads(path.read_text(encoding="utf-8")):
            index[item["id"]] = item
    return index


def find_pairs(results_dir, suite="both"):
    """Collect sorted pairs that have both baseline and skill outputs."""
    suites = ("docs", "replies") if suite == "both" else (suite,)
    grouped = {}
    for suite_name in suites:
        raw_dir = pathlib.Path(results_dir) / "raw" / suite_name
        if not raw_dir.is_dir():
            continue
        for p in sorted(raw_dir.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            cond = data.get("condition")
            if cond not in ("baseline", "skill"):
                continue
            key = (suite_name, data["model"], data["scenario"], int(data.get("run", 1)))
            grouped.setdefault(key, {})[cond] = data
    pairs = []
    for key in sorted(grouped):
        conds = grouped[key]
        if "baseline" in conds and "skill" in conds:
            suite_name, model, scenario_id, run_idx = key
            pairs.append(
                {
                    "suite": suite_name,
                    "model": model,
                    "scenario": scenario_id,
                    "run": run_idx,
                    "baseline": conds["baseline"],
                    "skill": conds["skill"],
                }
            )
    return pairs


def prepare_blind_eval(results_dir, out_dir, suite="both", seed=42, extra_scenario_files=None):
    """Write anonymized blind_worksheet.md, blind_scores_template.json, and blind_key.json."""
    out_path = pathlib.Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    pairs = find_pairs(results_dir, suite=suite)
    if not pairs:
        raise RuntimeError(f"No paired baseline/skill files found under {results_dir}/raw")

    scen_idx = load_scenario_index(extra_scenario_files)
    rng = random.Random(seed)

    key_entries = []
    score_template_items = []
    md_lines = [
        "# ارزیابی کور (Blind A/B Evaluation)",
        "",
        "این بسته برای سنجش کیفیت نگارش فنی فارسی توسط داوران بومی ساخته شده است.",
        "در هر جفت، دو متن (Version A و Version B) بدون نام مدل یا روش تولید آمده‌اند.",
        "",
        "## معیارهای امتیازدهی (۱ = ضعیف، ۵ = عالی)",
        "",
        "- `clarity`: وضوح، کوتاهی و فهم در یک بار خواندن",
        "- `accuracy`: دقت فنی، کامل بودن اطلاعات و حفظ کدها/خطاها",
        "- `natural_persian`: طبیعی و روان بودن نثر و رسم‌الخط فارسی",
        "- `winner`: انتخاب برندهٔ کلی (`\"A\"`، `\"B\"` یا `\"tie\"`)",
        "",
    ]

    for idx, pair in enumerate(pairs, 1):
        pair_id = f"pair-{idx:03d}"
        flip = rng.choice((False, True))
        if not flip:
            cond_a, cond_b = "baseline", "skill"
            text_a = pair["baseline"]["text"].strip()
            text_b = pair["skill"]["text"].strip()
        else:
            cond_a, cond_b = "skill", "baseline"
            text_a = pair["skill"]["text"].strip()
            text_b = pair["baseline"]["text"].strip()

        meta = scen_idx.get(pair["scenario"], {})
        prompt_text = meta.get("prompt", "")
        domain = meta.get("domain", pair["suite"])

        key_entries.append(
            {
                "pair_id": pair_id,
                "suite": pair["suite"],
                "domain": domain,
                "scenario": pair["scenario"],
                "model": pair["model"],
                "run": pair["run"],
                "A": cond_a,
                "B": cond_b,
            }
        )
        score_template_items.append(
            {
                "pair_id": pair_id,
                "suite": pair["suite"],
                "scenario": pair["scenario"],
                "winner": "",
                "A": {c: None for c in CRITERIA},
                "B": {c: None for c in CRITERIA},
                "notes": "",
            }
        )

        md_lines.extend(
            [
                f"## {pair_id} ({pair['suite']} / {pair['scenario']})",
                "",
            ]
        )
        if prompt_text:
            md_lines.extend([f"**Prompt / Task:** {prompt_text}", ""])
        md_lines.extend(
            [
                "### Version A",
                "",
                text_a,
                "",
                "### Version B",
                "",
                text_b,
                "",
                "**Score (`blind_scores_template.json`):** `winner` (`A` / `B` / `tie`), "
                "`clarity` (1-5), `accuracy` (1-5), `natural_persian` (1-5)",
                "",
                "---",
                "",
            ]
        )

    key_obj = {
        "seed": seed,
        "suite": suite,
        "results_dir": str(results_dir),
        "pairs": key_entries,
    }
    tpl_obj = {
        "reviewer": "",
        "instructions": "Fill winner ('A', 'B', or 'tie') and integer scores 1..5 for clarity, accuracy, natural_persian.",
        "items": score_template_items,
    }

    worksheet_path = out_path / "blind_worksheet.md"
    template_path = out_path / "blind_scores_template.json"
    key_path = out_path / "blind_key.json"

    worksheet_path.write_text("\n".join(md_lines).rstrip() + "\n", encoding="utf-8")
    template_path.write_text(json.dumps(tpl_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    key_path.write_text(json.dumps(key_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "pairs": len(pairs),
        "worksheet": worksheet_path,
        "template": template_path,
        "key": key_path,
    }


def _extract_items(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and isinstance(raw.get("items"), list):
        return raw["items"]
    raise ValueError("Score file must be a JSON object with 'items' list or a JSON list")


def score_blind_eval(key_path, score_paths):
    """Unblind one or more reviewer score sheets and compute win/tie/loss + rubric means."""
    key_data = json.loads(pathlib.Path(key_path).read_text(encoding="utf-8"))
    key_map = {p["pair_id"]: p for p in key_data["pairs"]}

    def empty_bucket():
        return {
            "evaluated": 0,
            "skill_wins": 0,
            "baseline_wins": 0,
            "ties": 0,
            "ratings": {cond: {c: [] for c in CRITERIA} for cond in ("baseline", "skill")},
        }

    overall = empty_bucket()
    by_suite = {}

    for spath in score_paths:
        items = _extract_items(json.loads(pathlib.Path(spath).read_text(encoding="utf-8")))
        for item in items:
            pid = item.get("pair_id")
            if pid not in key_map:
                continue
            winner_raw = str(item.get("winner") or "").strip()
            w_norm = winner_raw.casefold()
            if w_norm not in ("a", "b", "tie"):
                continue
            k = key_map[pid]
            suite_name = k["suite"]
            bucket_suite = by_suite.setdefault(suite_name, empty_bucket())

            if w_norm == "tie":
                outcome = "tie"
            else:
                chosen_cond = k[winner_raw.upper()]
                outcome = chosen_cond

            for b in (overall, bucket_suite):
                b["evaluated"] += 1
                if outcome == "skill":
                    b["skill_wins"] += 1
                elif outcome == "baseline":
                    b["baseline_wins"] += 1
                else:
                    b["ties"] += 1

                for side in ("A", "B"):
                    side_scores = item.get(side) or {}
                    cond = k[side]
                    for crit in CRITERIA:
                        val = side_scores.get(crit)
                        if isinstance(val, (int, float)) and not isinstance(val, bool):
                            b["ratings"][cond][crit].append(float(val))

    def finalize(b):
        n = b["evaluated"]
        means = {}
        for cond in ("baseline", "skill"):
            means[cond] = {}
            for crit in CRITERIA:
                vals = b["ratings"][cond][crit]
                means[cond][crit] = round(sum(vals) / len(vals), 2) if vals else None
        return {
            "evaluated": n,
            "skill_wins": b["skill_wins"],
            "baseline_wins": b["baseline_wins"],
            "ties": b["ties"],
            "skill_win_rate_pct": round(100.0 * b["skill_wins"] / n, 1) if n else 0.0,
            "non_loss_pct": round(100.0 * (b["skill_wins"] + b["ties"]) / n, 1) if n else 0.0,
            "mean_ratings": means,
        }

    return {
        "reviewers": len(score_paths),
        "overall": finalize(overall),
        "by_suite": {s: finalize(by_suite[s]) for s in sorted(by_suite)},
    }


def render_score_markdown(summary):
    """Render unblinded evaluation results as a Markdown summary."""
    ov = summary["overall"]
    lines = [
        "# Blind Native-Speaker Evaluation Summary",
        "",
        f"Reviewers: {summary['reviewers']} | Evaluated judgments: {ov['evaluated']}",
        "",
        f"- Skill wins: **{ov['skill_wins']}** ({ov['skill_win_rate_pct']}%)",
        f"- Baseline wins: **{ov['baseline_wins']}**",
        f"- Ties: **{ov['ties']}** (Skill win+tie: {ov['non_loss_pct']}%)",
        "",
        "| Subset | n | Skill wins | Baseline wins | Ties | Clarity (base->skill) | Accuracy (base->skill) | Natural Persian (base->skill) |",
        "|---|---:|---:|---:|---:|---|---|---|",
    ]
    rows = [("overall", ov)] + list(summary["by_suite"].items())
    for label, row in rows:
        mr = row["mean_ratings"]
        cells = []
        for crit in CRITERIA:
            b_val = mr["baseline"][crit]
            s_val = mr["skill"][crit]
            cells.append(f"{b_val if b_val is not None else '-'} -> {s_val if s_val is not None else '-'}")
        lines.append(
            f"| {label} | {row['evaluated']} | {row['skill_wins']} | {row['baseline_wins']} | {row['ties']} | "
            f"{cells[0]} | {cells[1]} | {cells[2]} |"
        )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Prepare and score blind native-speaker Persian evaluations.")
    sub = ap.add_subparsers(dest="command", required=True)

    prep = sub.add_parser("prepare", help="Create anonymized blind A/B worksheet and key")
    prep.add_argument("--results-dir", required=True, help="Benchmark output directory containing raw/")
    prep.add_argument("--out", required=True, help="Output directory for worksheet, template, and key")
    prep.add_argument("--suite", choices=("docs", "replies", "both"), default="both")
    prep.add_argument("--seed", type=int, default=42, help="Random seed for A/B ordering")
    prep.add_argument("--scenarios-file", action="append", default=[], help="Extra scenario JSON file(s)")

    sc = sub.add_parser("score", help="Unblind and summarize completed reviewer score JSON files")
    sc.add_argument("--key", required=True, help="Path to blind_key.json generated by prepare")
    sc.add_argument("--scores", nargs="+", required=True, help="One or more completed score JSON files")
    sc.add_argument("--json-out", default=None, help="Optional path to write JSON summary")

    args = ap.parse_args()
    if args.command == "prepare":
        res = prepare_blind_eval(
            args.results_dir,
            args.out,
            suite=args.suite,
            seed=args.seed,
            extra_scenario_files=args.scenarios_file,
        )
        print(f"Prepared {res['pairs']} blind pairs in {args.out}")
        print(f"  Worksheet: {res['worksheet']}")
        print(f"  Template:  {res['template']}")
        print(f"  Key (keep hidden from reviewers): {res['key']}")
        return 0

    summary = score_blind_eval(args.key, args.scores)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(render_score_markdown(summary), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
