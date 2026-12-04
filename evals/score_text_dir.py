#!/usr/bin/env python3
"""Score a directory of raw Persian text generations with sp_lint.

Files are named <model>__<condition>__<scenario>.txt, or
<condition>__<scenario>.txt for a single-model run. Prints one row per
model and a pooled row when multiple models are present.

Usage:
  python3 evals/score_text_dir.py evals/results/my-run/raw
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sp_lint  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SCEN = {s["id"]: s for s in json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))}


def clean(text):
    """Strip terminal color codes and CLI banner lines."""
    text = ANSI.sub("", text)
    return re.sub(r"^\s*>\s*build ·.*$", "", text, flags=re.M).strip()


def main(raw_dir):
    rows = {}
    for p in sorted(pathlib.Path(raw_dir).glob("*.txt")):
        parts = p.stem.split("__")
        if len(parts) == 3:
            model, cond, sid = parts
        elif len(parts) == 2:
            model, cond, sid = "(single)", parts[0], parts[1]
        else:
            continue
        if sid not in SCEN:
            continue
        text = clean(p.read_text(encoding="utf-8"))
        if not text.strip() or "session limit" in text or "Not logged in" in text:
            continue
        r = sp_lint.lint(text, SCEN[sid]["type"])
        v = sp_lint.reader_check(text)["counts"]
        m = rows.setdefault(model, {}).setdefault(cond, {"viol": 0, "words": 0, "em": 0, "bold": 0, "n": 0})
        m["viol"] += r["violations_total"]
        m["words"] += r["words"]
        m["n"] += 1
        m["em"] += v["em_dash"]
        m["bold"] += v["bold_spans"]
    conds = sorted({c for m in rows.values() for c in m}, key=lambda c: (c != "baseline", c))
    if not conds:
        print("no scorable files in", raw_dir)
        return
    print("| Model | Condition | n | viol/100w | Reduction vs " + conds[0] + " | em-dash | bold spans | words |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    pooled = {}
    for model, m in rows.items():
        base = 100 * m[conds[0]]["viol"] / max(1, m[conds[0]]["words"]) if conds[0] in m else None
        for c in conds:
            if c not in m:
                continue
            d = m[c]
            rate = 100 * d["viol"] / max(1, d["words"])
            red = f"{(base - rate) / base * 100:.1f}%" if base else "-"
            print(f"| {model} | {c} | {d['n']} | {rate:.2f} | {red} | {d['em']} | {d['bold']} | {d['words'] // max(1, d['n'])} |")
            q = pooled.setdefault(c, {"viol": 0, "words": 0})
            q["viol"] += d["viol"]
            q["words"] += d["words"]
    if len(rows) > 1:
        base = 100 * pooled[conds[0]]["viol"] / max(1, pooled[conds[0]]["words"])
        for c in conds:
            rate = 100 * pooled[c]["viol"] / max(1, pooled[c]["words"])
            red = f"{(base - rate) / base * 100:.1f}%" if base else "-"
            print(f"| pooled | {c} | | {rate:.2f} | {red} | | | |")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: score_text_dir.py RAW_DIR")
    main(sys.argv[1])
