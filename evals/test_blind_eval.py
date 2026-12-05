#!/usr/bin/env python3
"""Offline unit tests for evals/blind_eval.py."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import blind_eval as be  # noqa: E402


class TestBlindEval(unittest.TestCase):
    def _make_sample_results(self, root):
        docs = root / "raw" / "docs"
        replies = root / "raw" / "replies"
        docs.mkdir(parents=True)
        replies.mkdir(parents=True)

        entries = [
            (docs / "m__baseline__readme-intro__r1.json", "docs", "m-secret", "baseline", "readme-intro", "متن پایه قدیمی."),
            (docs / "m__skill__readme-intro__r1.json", "docs", "m-secret", "skill", "readme-intro", "متن ساده و دقیق."),
            (replies / "m__baseline__why-timeout__r1.json", "replies", "m-secret", "baseline", "why-timeout", "سوال خوبی است!"),
            (replies / "m__skill__why-timeout__r1.json", "replies", "m-secret", "skill", "why-timeout", "بله، امن است."),
        ]
        for path, suite, model, cond, scen, text in entries:
            path.write_text(
                json.dumps(
                    {"suite": suite, "model": model, "condition": cond, "scenario": scen, "run": 1, "text": text},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

    def test_prepare_anonymizes_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = pathlib.Path(d)
            res_dir = tmp / "results"
            self._make_sample_results(res_dir)
            out1 = tmp / "pkt1"
            out2 = tmp / "pkt2"

            info1 = be.prepare_blind_eval(res_dir, out1, seed=7)
            be.prepare_blind_eval(res_dir, out2, seed=7)

            self.assertEqual(info1["pairs"], 2)
            ws1 = (out1 / "blind_worksheet.md").read_text(encoding="utf-8")
            ws2 = (out2 / "blind_worksheet.md").read_text(encoding="utf-8")
            self.assertEqual(ws1, ws2)

            # No leakage of condition names or model slug inside the reviewer worksheet/template.
            tpl_text = (out1 / "blind_scores_template.json").read_text(encoding="utf-8")
            for leak in ("baseline", "skill", "m-secret"):
                self.assertNotIn(leak, ws1.lower())
                self.assertNotIn(leak, tpl_text.lower())

            key = json.loads((out1 / "blind_key.json").read_text(encoding="utf-8"))
            self.assertEqual(len(key["pairs"]), 2)
            for p in key["pairs"]:
                self.assertEqual({p["A"], p["B"]}, {"baseline", "skill"})

    def test_score_unblinds_winners_ties_and_multiple_reviewers(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = pathlib.Path(d)
            res_dir = tmp / "results"
            self._make_sample_results(res_dir)
            pkt = tmp / "pkt"
            be.prepare_blind_eval(res_dir, pkt, seed=11)

            key = json.loads((pkt / "blind_key.json").read_text(encoding="utf-8"))
            side_for_skill = {p["pair_id"]: ("A" if p["A"] == "skill" else "B") for p in key["pairs"]}
            side_for_base = {p["pair_id"]: ("B" if p["A"] == "skill" else "A") for p in key["pairs"]}

            # Reviewer 1 picks skill on both pairs with higher ratings.
            r1 = json.loads((pkt / "blind_scores_template.json").read_text(encoding="utf-8"))
            for item in r1["items"]:
                pid = item["pair_id"]
                item["winner"] = side_for_skill[pid]
                item[side_for_skill[pid]] = {"clarity": 5, "accuracy": 5, "natural_persian": 5}
                item[side_for_base[pid]] = {"clarity": 3, "accuracy": 4, "natural_persian": 3}

            # Reviewer 2 picks skill on pair-001 and tie on pair-002.
            r2 = json.loads((pkt / "blind_scores_template.json").read_text(encoding="utf-8"))
            for idx, item in enumerate(r2["items"]):
                pid = item["pair_id"]
                item["winner"] = side_for_skill[pid] if idx == 0 else "tie"
                item[side_for_skill[pid]] = {"clarity": 4, "accuracy": 5, "natural_persian": 4}
                item[side_for_base[pid]] = {"clarity": 2, "accuracy": 4, "natural_persian": 4}

            s1_path = tmp / "r1.json"
            s2_path = tmp / "r2.json"
            s1_path.write_text(json.dumps(r1, ensure_ascii=False), encoding="utf-8")
            s2_path.write_text(json.dumps(r2, ensure_ascii=False), encoding="utf-8")

            summary = be.score_blind_eval(pkt / "blind_key.json", [s1_path, s2_path])
            ov = summary["overall"]
            self.assertEqual(summary["reviewers"], 2)
            self.assertEqual(ov["evaluated"], 4)
            self.assertEqual(ov["skill_wins"], 3)
            self.assertEqual(ov["baseline_wins"], 0)
            self.assertEqual(ov["ties"], 1)
            self.assertEqual(ov["skill_win_rate_pct"], 75.0)
            self.assertEqual(ov["non_loss_pct"], 100.0)
            self.assertEqual(ov["mean_ratings"]["skill"]["clarity"], 4.5)
            self.assertEqual(ov["mean_ratings"]["baseline"]["clarity"], 2.5)
            self.assertEqual(summary["by_suite"]["docs"]["skill_wins"], 2)
            self.assertEqual(summary["by_suite"]["replies"]["ties"], 1)

            md = be.render_score_markdown(summary)
            self.assertIn("Skill wins: **3** (75.0%)", md)

    def test_cli_prepare_and_score_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = pathlib.Path(d)
            res_dir = tmp / "results"
            self._make_sample_results(res_dir)
            pkt = tmp / "pkt"
            p1 = subprocess.run(
                [sys.executable, str(HERE / "blind_eval.py"), "prepare", "--results-dir", str(res_dir), "--out", str(pkt)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            tpl = json.loads((pkt / "blind_scores_template.json").read_text(encoding="utf-8"))
            for item in tpl["items"]:
                item["winner"] = "tie"
            scored = tmp / "scored.json"
            scored.write_text(json.dumps(tpl), encoding="utf-8")
            p2 = subprocess.run(
                [sys.executable, str(HERE / "blind_eval.py"), "score", "--key", str(pkt / "blind_key.json"), "--scores", str(scored)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertIn("Ties: **2**", p2.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
