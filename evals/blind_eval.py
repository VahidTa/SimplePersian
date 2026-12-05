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
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
CRITERIA = ("clarity", "naturalness", "accuracy", "completeness", "readability")
CRITERIA_ALIASES = {"natural_persian": "naturalness"}
Z_95 = 1.959963984540054
_T_CRIT_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def _t_crit_95(df):
    if df <= 0:
        return Z_95
    return _T_CRIT_95.get(df, Z_95)


def wilson_ci_pct(k, n, z=Z_95):
    """Return 95% Wilson score confidence interval [low_pct, high_pct] or None if n <= 0."""
    if n <= 0:
        return None
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    lo = max(0.0, 100.0 * (center - half))
    hi = min(100.0, 100.0 * (center + half))
    return [round(lo, 1), round(hi, 1)]


def mean_ci95(values):
    """Return sample size, mean, and 95% t-interval for a numeric sample."""
    n = len(values)
    if n == 0:
        return {"n": 0, "mean": None, "ci95": None}
    m = sum(values) / n
    if n < 2:
        return {"n": 1, "mean": round(m, 2), "ci95": None}
    var = sum((x - m) ** 2 for x in values) / (n - 1)
    se = math.sqrt(var / n)
    half = _t_crit_95(n - 1) * se
    return {"n": n, "mean": round(m, 2), "ci95": [round(m - half, 2), round(m + half, 2)]}


def compute_agreement(judgments_by_pair, ratings_by_pair, num_reviewers):
    """Compute pairwise agreement %, Cohen's kappa (2 raters), Fleiss' kappa (>=2 raters), and rating diffs."""
    shared_pairs = sum(1 for entries in judgments_by_pair.values() if len(entries) >= 2)
    total_cmp = 0
    agree_cmp = 0
    for entries in judgments_by_pair.values():
        for i in range(len(entries)):
            for j in range(i + 1, len(entries)):
                total_cmp += 1
                if entries[i][1] == entries[j][1]:
                    agree_cmp += 1
    pairwise_pct = round(100.0 * agree_cmp / total_cmp, 1) if total_cmp else None

    cohens_kappa = None
    if num_reviewers == 2:
        both = []
        for entries in judgments_by_pair.values():
            by_rev = dict(entries)
            if 0 in by_rev and 1 in by_rev:
                both.append((by_rev[0], by_rev[1]))
        n = len(both)
        if n > 0:
            cats = ("skill", "baseline", "tie")
            po = sum(1 for a, b in both if a == b) / n
            pe = sum(
                (sum(1 for a, _ in both if a == c) / n) * (sum(1 for _, b in both if b == c) / n)
                for c in cats
            )
            if abs(1.0 - pe) < 1e-12:
                cohens_kappa = 1.0 if abs(1.0 - po) < 1e-12 else 0.0
            else:
                cohens_kappa = round((po - pe) / (1.0 - pe), 3)

    fleiss_kappa = None
    if num_reviewers >= 2:
        full_items = [entries for entries in judgments_by_pair.values() if len(entries) == num_reviewers]
        n_items = len(full_items)
        if n_items > 0:
            cats = ("skill", "baseline", "tie")
            m = num_reviewers
            cat_totals = {c: 0 for c in cats}
            p_i_sum = 0.0
            for entries in full_items:
                counts = {c: 0 for c in cats}
                for _, label in entries:
                    counts[label] += 1
                    cat_totals[label] += 1
                p_i_sum += (sum(cnt * cnt for cnt in counts.values()) - m) / (m * (m - 1))
            p_bar = p_i_sum / n_items
            total_judgments = n_items * m
            p_e = sum((cnt / total_judgments) ** 2 for cnt in cat_totals.values())
            if abs(1.0 - p_e) < 1e-12:
                fleiss_kappa = 1.0 if abs(1.0 - p_bar) < 1e-12 else 0.0
            else:
                fleiss_kappa = round((p_bar - p_e) / (1.0 - p_e), 3)

    mean_abs_diff = {}
    for crit in CRITERIA:
        diffs = []
        for (_, _, k_crit), vals in ratings_by_pair.items():
            if k_crit != crit or len(vals) < 2:
                continue
            for i in range(len(vals)):
                for j in range(i + 1, len(vals)):
                    diffs.append(abs(vals[i] - vals[j]))
        mean_abs_diff[crit] = round(sum(diffs) / len(diffs), 2) if diffs else None

    return {
        "shared_pairs": shared_pairs,
        "pairwise_agreement_pct": pairwise_pct,
        "cohens_kappa": cohens_kappa,
        "fleiss_kappa": fleiss_kappa,
        "mean_abs_rating_diff": mean_abs_diff,
    }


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
        "- `clarity`: وضوح — آیا خواننده متن را به‌راحتی می‌فهمد؟",
        "- `naturalness`: طبیعی بودن — آیا نثر شبیه فارسی طبیعی و معیار است؟",
        "- `accuracy`: دقت فنی — آیا اطلاعات فنی، اصطلاح‌ها و دستورها درست هستند؟",
        "- `completeness`: کامل بودن — آیا همهٔ واقعیت‌ها، شرط‌ها و هشدارهای ضروری حفظ شده‌اند؟",
        "- `readability`: خوانایی — آیا خواننده متن را در یک بار خواندن متوجه می‌شود؟",
        "- `info_loss`: آیا نسخه برای کوتاه‌سازی، واقعیت فنی، پرچم یا هشدار مهمی را حذف کرده است (`true` / `false`)",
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
                "A": {**{c: None for c in CRITERIA}, "info_loss": None},
                "B": {**{c: None for c in CRITERIA}, "info_loss": None},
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
                "`clarity` (1-5), `naturalness` (1-5), `accuracy` (1-5), `completeness` (1-5), `readability` (1-5), "
                "`info_loss` (`true` / `false`)",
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
        "instructions": "Fill winner ('A', 'B', or 'tie'), integer scores 1..5 for clarity/naturalness/accuracy/completeness/readability, and info_loss boolean (true/false).",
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
    """Unblind reviewer score sheets: win/tie/loss with Wilson 95% CIs, paired deltas, agreement, and info_loss."""
    key_data = json.loads(pathlib.Path(key_path).read_text(encoding="utf-8"))
    key_map = {p["pair_id"]: p for p in key_data["pairs"]}

    def empty_bucket():
        return {
            "evaluated": 0,
            "skill_wins": 0,
            "baseline_wins": 0,
            "ties": 0,
            "ratings": {cond: {c: [] for c in CRITERIA} for cond in ("baseline", "skill")},
            "paired_deltas": {c: [] for c in CRITERIA},
            "info_loss": {cond: [] for cond in ("baseline", "skill")},
            "skill_only_loss_pairs": {},
        }

    overall = empty_bucket()
    by_suite = {}
    judgments_by_pair = {}
    ratings_by_pair = {}

    for rev_idx, spath in enumerate(score_paths):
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
                outcome = k[winner_raw.upper()]

            judgments_by_pair.setdefault(pid, []).append((rev_idx, outcome))

            pair_crit = {c: {} for c in CRITERIA}
            pair_loss = {}
            for side in ("A", "B"):
                side_scores = item.get(side) or {}
                cond = k[side]
                for crit in CRITERIA:
                    val = side_scores.get(crit)
                    if val is None:
                        for alias, canonical in CRITERIA_ALIASES.items():
                            if canonical == crit and alias in side_scores:
                                val = side_scores.get(alias)
                                break
                    if isinstance(val, (int, float)) and not isinstance(val, bool):
                        fval = float(val)
                        pair_crit[crit][cond] = fval
                        ratings_by_pair.setdefault((pid, cond, crit), []).append(fval)
                il = side_scores.get("info_loss")
                if isinstance(il, bool):
                    pair_loss[cond] = il

            for b in (overall, bucket_suite):
                b["evaluated"] += 1
                if outcome == "skill":
                    b["skill_wins"] += 1
                elif outcome == "baseline":
                    b["baseline_wins"] += 1
                else:
                    b["ties"] += 1

                for crit in CRITERIA:
                    for cond, fval in pair_crit[crit].items():
                        b["ratings"][cond][crit].append(fval)
                    if "skill" in pair_crit[crit] and "baseline" in pair_crit[crit]:
                        b["paired_deltas"][crit].append(pair_crit[crit]["skill"] - pair_crit[crit]["baseline"])

                for cond, il in pair_loss.items():
                    b["info_loss"][cond].append(il)
                if pair_loss.get("skill") is True and pair_loss.get("baseline") is False:
                    b["skill_only_loss_pairs"][pid] = {
                        "pair_id": pid,
                        "scenario": k["scenario"],
                        "suite": k["suite"],
                    }

    def finalize(b):
        n = b["evaluated"]
        rating_stats = {
            cond: {c: mean_ci95(b["ratings"][cond][c]) for c in CRITERIA}
            for cond in ("baseline", "skill")
        }
        means = {
            cond: {c: rating_stats[cond][c]["mean"] for c in CRITERIA}
            for cond in ("baseline", "skill")
        }
        deltas = {c: mean_ci95(b["paired_deltas"][c]) for c in CRITERIA}
        b_loss = b["info_loss"]["baseline"]
        s_loss = b["info_loss"]["skill"]
        b_cnt = sum(1 for x in b_loss if x)
        s_cnt = sum(1 for x in s_loss if x)
        return {
            "evaluated": n,
            "skill_wins": b["skill_wins"],
            "baseline_wins": b["baseline_wins"],
            "ties": b["ties"],
            "skill_win_rate_pct": round(100.0 * b["skill_wins"] / n, 1) if n else 0.0,
            "skill_win_rate_ci95_pct": wilson_ci_pct(b["skill_wins"], n),
            "non_loss_pct": round(100.0 * (b["skill_wins"] + b["ties"]) / n, 1) if n else 0.0,
            "non_loss_ci95_pct": wilson_ci_pct(b["skill_wins"] + b["ties"], n),
            "mean_ratings": means,
            "rating_stats": rating_stats,
            "paired_deltas": deltas,
            "info_loss": {
                "baseline_count": b_cnt,
                "baseline_evaluated": len(b_loss),
                "baseline_rate_pct": round(100.0 * b_cnt / len(b_loss), 1) if b_loss else None,
                "skill_count": s_cnt,
                "skill_evaluated": len(s_loss),
                "skill_rate_pct": round(100.0 * s_cnt / len(s_loss), 1) if s_loss else None,
                "skill_only_loss_pairs": [b["skill_only_loss_pairs"][p] for p in sorted(b["skill_only_loss_pairs"])],
            },
        }

    return {
        "reviewers": len(score_paths),
        "agreement": compute_agreement(judgments_by_pair, ratings_by_pair, len(score_paths)),
        "overall": finalize(overall),
        "by_suite": {s: finalize(by_suite[s]) for s in sorted(by_suite)},
    }


def _fmt_ci_pct(ci):
    return f" [95% CI: {ci[0]}%–{ci[1]}%]" if ci else ""


def _fmt_stat(st):
    if st["mean"] is None:
        return "-"
    if st["ci95"] is None:
        return f"{st['mean']}"
    return f"{st['mean']} ({st['ci95'][0]} to {st['ci95'][1]})"


def render_score_markdown(summary):
    """Render unblinded evaluation results as a Markdown summary."""
    ov = summary["overall"]
    win_ci = _fmt_ci_pct(ov.get("skill_win_rate_ci95_pct"))
    non_loss_ci = _fmt_ci_pct(ov.get("non_loss_ci95_pct"))
    lines = [
        "# Blind Native-Speaker Evaluation Summary",
        "",
        f"Reviewers: {summary['reviewers']} | Evaluated judgments: {ov['evaluated']}",
        "",
        f"- Skill wins: **{ov['skill_wins']}** ({ov['skill_win_rate_pct']}%{win_ci})",
        f"- Baseline wins: **{ov['baseline_wins']}**",
        f"- Ties: **{ov['ties']}** (Skill win+tie: {ov['non_loss_pct']}%{non_loss_ci})",
    ]
    il = ov.get("info_loss") or {}
    if il.get("baseline_evaluated") or il.get("skill_evaluated"):
        b_il = f"{il['baseline_count']}/{il['baseline_evaluated']} ({il['baseline_rate_pct']}%)" if il.get("baseline_evaluated") else "-"
        s_il = f"{il['skill_count']}/{il['skill_evaluated']} ({il['skill_rate_pct']}%)" if il.get("skill_evaluated") else "-"
        flagged = ", ".join(p["pair_id"] for p in il.get("skill_only_loss_pairs") or []) or "none"
        lines.append(f"- Information loss: baseline {b_il}, skill {s_il} (skill-only loss pairs: {flagged})")

    lines.extend(
        [
            "",
            "| Subset | n | Skill wins | Baseline wins | Ties | Skill win rate (95% CI) | Non-loss (95% CI) |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
    )
    rows = [("overall", ov)] + list(summary["by_suite"].items())
    for label, row in rows:
        wci = row.get("skill_win_rate_ci95_pct")
        nci = row.get("non_loss_ci95_pct")
        w_str = f"{row['skill_win_rate_pct']}% ({wci[0]}%–{wci[1]}%)" if wci else f"{row['skill_win_rate_pct']}%"
        n_str = f"{row['non_loss_pct']}% ({nci[0]}%–{nci[1]}%)" if nci else f"{row['non_loss_pct']}%"
        lines.append(
            f"| {label} | {row['evaluated']} | {row['skill_wins']} | {row['baseline_wins']} | {row['ties']} | "
            f"{w_str} | {n_str} |"
        )

    rs = ov.get("rating_stats") or {}
    pd = ov.get("paired_deltas") or {}
    if rs and pd:
        lines.extend(
            [
                "",
                "## Criteria breakdown (1–5 scale, 95% CI)",
                "",
                "| Criterion | Baseline (95% CI) | Skill (95% CI) | Paired delta skill-base (95% CI) |",
                "|---|---|---|---|",
            ]
        )
        for crit in CRITERIA:
            b_cell = _fmt_stat(rs["baseline"][crit])
            s_cell = _fmt_stat(rs["skill"][crit])
            d_cell = _fmt_stat(pd[crit])
            lines.append(f"| {crit} | {b_cell} | {s_cell} | {d_cell} |")

    ag = summary.get("agreement") or {}
    if summary["reviewers"] >= 2 and ag.get("shared_pairs"):
        kappa_parts = []
        if ag.get("cohens_kappa") is not None:
            kappa_parts.append(f"Cohen's kappa: **{ag['cohens_kappa']}**")
        if ag.get("fleiss_kappa") is not None:
            kappa_parts.append(f"Fleiss' kappa: **{ag['fleiss_kappa']}**")
        kappa_text = " | ".join(kappa_parts)
        diff_parts = [
            f"{crit}: {ag['mean_abs_rating_diff'][crit]}"
            for crit in CRITERIA
            if ag["mean_abs_rating_diff"].get(crit) is not None
        ]
        lines.extend(
            [
                "",
                "## Inter-rater agreement",
                "",
                f"- Shared pairs: {ag['shared_pairs']} | Pairwise winner agreement: **{ag['pairwise_agreement_pct']}%**"
                + (f" | {kappa_text}" if kappa_text else ""),
            ]
        )
        if diff_parts:
            lines.append("- Mean absolute rating difference (1–5 scale): " + ", ".join(diff_parts))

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
