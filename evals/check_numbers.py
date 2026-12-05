#!/usr/bin/env python3
"""Verify published benchmark numbers against committed raw outputs.

Recomputes every metric from committed result runs using the current sp_lint.py
and asserts that each results.json, RESULTS.md, README.md, and README.fa.md
match without drift.

Usage:
  python3 evals/check_numbers.py
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import run_api_bench as rab  # noqa: E402
import sp_lint  # noqa: E402

RUNS = (
    (HERE / "results" / "agy-2026-12-05", HERE / "scenarios.json", None),
    (HERE / "results" / "openrouter-2026-12-05", HERE / "scenarios.json", None),
    (
        HERE / "results" / "networking-2026-12-05",
        HERE / "scenarios_networking.json",
        ROOT / "examples" / "dictionaries" / "networking.simple-persian.json",
    ),
)


def recompute(res_dir, scenarios_path, lint_config_path=None):
    scen_types = {s["id"]: s["type"] for s in json.loads(scenarios_path.read_text(encoding="utf-8"))}
    lint_cfg = sp_lint.load_config(lint_config_path) if lint_config_path else None
    doc_files = sorted((res_dir / "raw" / "docs").glob("*.json"))
    reply_files = sorted((res_dir / "raw" / "replies").glob("*.json"))
    if not doc_files or not reply_files:
        raise RuntimeError(f"Missing raw benchmark files in {res_dir / 'raw'}")

    doc_by_model = {}
    cat_totals = {c: {cat: 0 for cat in sp_lint.ALL_CATEGORIES} for c in rab.CONDITIONS}
    all_raw = []

    for p in doc_files:
        d = json.loads(p.read_text(encoding="utf-8"))
        all_raw.append(d)
        sc_type = d.get("type") or scen_types[d["scenario"]]
        lint = sp_lint.lint(d["text"], sc_type, config=lint_cfg)
        d["lint"] = lint
        doc_by_model.setdefault(d["model"], {c: [] for c in rab.CONDITIONS})[d["condition"]].append(d)
        for cat, val in lint["violations"].items():
            cat_totals[d["condition"]][cat] += val

    doc_models = []
    for model in sorted(doc_by_model):
        row = {"model": model}
        for cond in rab.CONDITIONS:
            runs = doc_by_model[model][cond]
            total_words = sum(r["lint"]["words"] for r in runs)
            total_viol = sum(r["lint"]["violations_total"] for r in runs)
            row[f"{cond}_viol_per_100w"] = round(100.0 * total_viol / max(1, total_words), 2)
            row[f"{cond}_mean_sentence"] = round(sum(r["lint"]["mean_sentence_words"] for r in runs) / len(runs), 1)
            row[f"{cond}_mean_words"] = round(total_words / len(runs), 1)
            row[f"{cond}_output_tokens"] = round(sum((r.get("completion_tokens") or 0) for r in runs) / len(runs))
            row[f"{cond}_reasoning_tokens"] = round(sum((r.get("reasoning_tokens") or 0) for r in runs) / len(runs))
            row[f"{cond}_n"] = len(runs)
        b, s = row["baseline_viol_per_100w"], row["skill_viol_per_100w"]
        row["reduction_pct"] = round(100.0 * (b - s) / b, 1)
        doc_models.append(row)

    rep_by_model = {}
    for p in reply_files:
        d = json.loads(p.read_text(encoding="utf-8"))
        all_raw.append(d)
        d["score"] = rab.score_reply(d["text"])
        rep_by_model.setdefault(d["model"], {c: [] for c in rab.CONDITIONS})[d["condition"]].append(d)

    reply_rows = []
    reply_models = []
    for model in sorted(rep_by_model):
        vis_by_cond = {}
        for cond in rab.CONDITIONS:
            rs = rep_by_model[model][cond]
            n = len(rs)
            vis = sum(x["score"]["visible_total"] for x in rs)
            vis_by_cond[cond] = vis
            reply_rows.append(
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
        bv, sv = vis_by_cond["baseline"], vis_by_cond["skill"]
        reply_models.append(
            {
                "model": model,
                "baseline_visible_total": bv,
                "skill_visible_total": sv,
                "visible_reduction_pct": round(100.0 * (bv - sv) / bv, 1),
            }
        )

    max_rt = max((r.get("reasoning_tokens") or 0 for r in all_raw), default=0)
    return {
        "docs": {
            "runs": len(doc_files),
            "max_reasoning_tokens": max_rt,
            "models": doc_models,
            "categories": cat_totals,
        },
        "replies": {
            "runs": len(reply_files),
            "models": reply_models,
            "rows": reply_rows,
        },
    }


def require_tokens(path, label, tokens):
    text = path.read_text(encoding="utf-8")
    missing = [str(tok) for tok in tokens if str(tok) not in text]
    if missing:
        raise AssertionError(f"{label} ({path.name}) missing recomputed value(s): {missing}")


def main():
    readme_tokens = []
    summaries = []
    for res_dir, scenarios_path, lint_config_path in RUNS:
        expected = recompute(res_dir, scenarios_path, lint_config_path)
        committed = json.loads((res_dir / "results.json").read_text(encoding="utf-8"))
        for key in ("docs", "replies"):
            if committed.get(key) != expected[key]:
                raise AssertionError(
                    f"{res_dir.name}/results.json mismatch in '{key}':\n"
                    f"committed={committed.get(key)}\nexpected={expected[key]}"
                )

        doc_m = expected["docs"]["models"][0]
        rep_m = expected["replies"]["models"][0]
        rep_base, rep_skill = expected["replies"]["rows"]

        run_tokens = [
            doc_m["model"],
            doc_m["baseline_viol_per_100w"],
            doc_m["skill_viol_per_100w"],
            f"{doc_m['reduction_pct']}%",
            doc_m["baseline_mean_sentence"],
            doc_m["skill_mean_sentence"],
            doc_m["baseline_mean_words"],
            doc_m["skill_mean_words"],
            rep_base["words"],
            rep_skill["words"],
            rep_base["em_dash"],
            rep_base["bold_spans"],
            rep_skill["bold_spans"],
            rep_base["headers"],
            rep_base["bullets"],
            rep_skill["bullets"],
            rep_m["baseline_visible_total"],
            rep_m["skill_visible_total"],
            f"{rep_m['visible_reduction_pct']}%",
        ]
        require_tokens(res_dir / "RESULTS.md", f"{res_dir.name}/RESULTS.md", run_tokens + [expected["docs"]["max_reasoning_tokens"]])
        readme_tokens.extend(run_tokens)
        summaries.append(
            f"{res_dir.name}/{doc_m['model']}: docs {doc_m['baseline_viol_per_100w']}->{doc_m['skill_viol_per_100w']} "
            f"(-{doc_m['reduction_pct']}%), replies {rep_m['baseline_visible_total']}->{rep_m['skill_visible_total']} "
            f"(-{rep_m['visible_reduction_pct']}%)"
        )

    require_tokens(ROOT / "README.md", "README.md", readme_tokens)
    require_tokens(ROOT / "README.fa.md", "README.fa.md", readme_tokens)

    print("check_numbers OK:", " | ".join(summaries))


if __name__ == "__main__":
    main()
