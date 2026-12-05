#!/usr/bin/env python3
"""Offline unit tests for evals/run_api_bench.py."""
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import run_api_bench as rab  # noqa: E402


class DummyResp:
    def __init__(self, payload):
        self._data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestRunApiBench(unittest.TestCase):
    def test_shipped_skill_and_reply_prompt_extraction(self):
        skill = rab.strip_frontmatter((ROOT / "skills" / "simple-persian" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse(skill.lstrip().startswith("---"))
        self.assertIn("# فارسی ساده", skill)

        rep = rab.fenced_rule_block((ROOT / "prompts" / "system-prompt.md").read_text(encoding="utf-8"))
        self.assertIn("پاسخ در گفتگو", rep)
        self.assertNotIn("Standalone system prompt", rep)
        self.assertNotIn("Word-budget", rep)

    def test_safe_model_name(self):
        self.assertEqual(rab.safe_model_name("anthropic/claude-sonnet-4.5"), "anthropic_claude-sonnet-4.5")
        self.assertEqual(rab.safe_model_name("openai/gpt-4.1-mini"), "openai_gpt-4.1-mini")

    def test_resolve_endpoint_prefers_openrouter(self):
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-1", "OPENAI_API_KEY": "sk-oa-1"}, clear=True):
            key, url = rab.resolve_endpoint()
            self.assertEqual(key, "sk-or-1")
            self.assertEqual(url, "https://openrouter.ai/api/v1")

        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-oa-2"}, clear=True):
            key, url = rab.resolve_endpoint()
            self.assertEqual(key, "sk-oa-2")
            self.assertEqual(url, "https://api.openai.com/v1")

        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-1"}, clear=True):
            key, url = rab.resolve_endpoint("https://custom.example/v1/")
            self.assertEqual(url, "https://custom.example/v1")

    def test_call_api_sends_openrouter_headers_and_parses_response(self):
        captured = {}

        def fake_urlopen(req, timeout=0):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return DummyResp(
                {
                    "choices": [{"message": {"content": "این ابزار جدول‌ها را کپی می‌کند."}}],
                    "usage": {"prompt_tokens": 120, "completion_tokens": 15, "total_tokens": 135, "cost": 0.0002},
                }
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = rab.call_api(
                [{"role": "user", "content": "توضیح بده"}],
                model="openai/gpt-4.1-mini",
                api_key="sk-test",
                base_url="https://openrouter.ai/api/v1",
                temperature=0.2,
            )

        self.assertEqual(captured["url"], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer sk-test")
        self.assertEqual(captured["headers"]["X-title"], "SimplePersian Benchmark")
        self.assertEqual(captured["body"]["temperature"], 0.2)
        self.assertEqual(res["text"], "این ابزار جدول‌ها را کپی می‌کند.")
        self.assertEqual(res["completion_tokens"], 15)
        self.assertEqual(res["cost"], 0.0002)

    def test_extract_content_handles_part_lists(self):
        data = {"choices": [{"message": {"content": [{"type": "text", "text": "بخش اول "}, {"type": "text", "text": "بخش دوم."}]}}]}
        self.assertEqual(rab.extract_content(data), "بخش اول بخش دوم.")

    def test_aggregate_and_report_builds_summary_and_markdown(self):
        doc_scenarios = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d)
            (out / "raw" / "docs").mkdir(parents=True)
            (out / "raw" / "replies").mkdir(parents=True)

            (out / "raw" / "docs" / "openai_gpt-4.1-mini__baseline__readme-intro__r1.json").write_text(
                json.dumps(
                    {
                        "model": "openai/gpt-4.1-mini",
                        "condition": "baseline",
                        "scenario": "readme-intro",
                        "type": "descriptive",
                        "completion_tokens": 100,
                        "text": "این ابزار قدرتمند می‌باشد که به طور یکپارچه کار می‌کند.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (out / "raw" / "docs" / "openai_gpt-4.1-mini__skill__readme-intro__r1.json").write_text(
                json.dumps(
                    {
                        "model": "openai/gpt-4.1-mini",
                        "condition": "skill",
                        "scenario": "readme-intro",
                        "type": "descriptive",
                        "completion_tokens": 60,
                        "text": "این ابزار جدول‌ها را به S3 کپی می‌کند.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (out / "raw" / "replies" / "openai_gpt-4.1-mini__baseline__why-timeout__r1.json").write_text(
                json.dumps(
                    {
                        "model": "openai/gpt-4.1-mini",
                        "condition": "baseline",
                        "scenario": "why-timeout",
                        "text": "سوال خوبی است! **پاسخ** — این روش قدرتمند میشه.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (out / "raw" / "replies" / "openai_gpt-4.1-mini__skill__why-timeout__r1.json").write_text(
                json.dumps(
                    {
                        "model": "openai/gpt-4.1-mini",
                        "condition": "skill",
                        "scenario": "why-timeout",
                        "text": "بله، امن است چون درخواست هم‌توان است.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            summary, md = rab.aggregate_and_report(out, doc_scenarios, preferred_models=["openai/gpt-4.1-mini"])
            self.assertEqual(summary["docs"]["runs"], 2)
            self.assertEqual(summary["docs"]["models"][0]["reduction_pct"], 100.0)
            self.assertEqual(summary["replies"]["runs"], 2)
            self.assertTrue((out / "RESULTS.md").exists())
            self.assertTrue((out / "results.json").exists())
            self.assertIn("100.0%", md)
            self.assertIn("bureaucratic_verb", md)

    def test_call_api_raises_fatal_on_401_and_402_without_retry(self):
        calls = 0

        def fake_urlopen(req, timeout=0):
            nonlocal calls
            calls += 1
            raise urllib.error.HTTPError(
                req.full_url,
                401,
                "Unauthorized",
                {},
                io.BytesIO(b'{"error":"invalid api key"}'),
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(rab.FatalAPIError):
                rab.call_api(
                    [{"role": "user", "content": "سلام"}],
                    model="openai/gpt-4.1-mini",
                    api_key="bad",
                    base_url="https://openrouter.ai/api/v1",
                )
        self.assertEqual(calls, 1)

    def test_list_free_models_filters_and_sorts(self):
        payload = {
            "data": [
                {"id": "openai/gpt-4.1-mini"},
                {"id": "qwen/qwen3-32b:free"},
                {"id": "deepseek/deepseek-chat:free"},
            ]
        }
        with mock.patch("urllib.request.urlopen", return_value=DummyResp(payload)):
            got = rab.list_free_models("https://openrouter.ai/api/v1")
        self.assertEqual(got, ["deepseek/deepseek-chat:free", "qwen/qwen3-32b:free"])

    def test_extract_content_diagnoses_null_reasoning_truncation(self):
        data = {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": None, "reasoning": "thinking..."},
                }
            ]
        }
        with self.assertRaises(RuntimeError) as ctx:
            rab.extract_content(data)
        self.assertIn("finish_reason='length'", str(ctx.exception))
        self.assertIn("has_reasoning=True", str(ctx.exception))

    def test_call_agy_parses_json_and_runs_from_tmp(self):
        captured = {}

        def fake_run(cmd, capture_output=True, text=True, timeout=0, cwd=None):
            captured["cmd"] = cmd
            captured["cwd"] = cwd
            return mock.Mock(
                returncode=0,
                stdout=json.dumps(
                    {
                        "status": "SUCCESS",
                        "response": "پاسخ فارسی تمیز.\n",
                        "duration_seconds": 1.25,
                        "usage": {"input_tokens": 500, "output_tokens": 12, "thinking_tokens": 3, "total_tokens": 515},
                    },
                    ensure_ascii=False,
                ),
                stderr="",
            )

        with mock.patch("subprocess.run", side_effect=fake_run):
            res = rab.call_agy(
                [{"role": "system", "content": "RULES"}, {"role": "user", "content": "TASK"}],
                model="gemini-4-carbon-low",
            )
        self.assertEqual(captured["cwd"], "/tmp")
        self.assertIn("--disable-slash-commands", captured["cmd"])
        self.assertEqual(res["text"], "پاسخ فارسی تمیز.\n")
        self.assertEqual(res["completion_tokens"], 12)
        self.assertEqual(res["reasoning_tokens"], 3)
        self.assertEqual(res["duration_ms"], 1250)

    def test_load_scenarios_splits_extended_file(self):
        docs, replies = rab.load_scenarios(HERE / "scenarios_extended.json")
        self.assertEqual(len(docs), 14)
        self.assertEqual(len(replies), 2)
        self.assertTrue(all(d["type"] in ("procedural", "descriptive") for d in docs))
        self.assertTrue(all(r["type"] == "reply" for r in replies))
        domains = {s["domain"] for s in docs + replies}
        self.assertEqual(len(domains), 8)

    def test_aggregate_and_report_honors_lint_config(self):
        net_cfg = rab.sp_lint.load_config(ROOT / "examples" / "dictionaries" / "networking.simple-persian.json")
        net_scen = json.loads((HERE / "scenarios_networking.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d)
            (out / "raw" / "docs").mkdir(parents=True)
            (out / "raw" / "docs" / "m__baseline__net-evpn-vxlan-fabric__r1.json").write_text(
                json.dumps(
                    {
                        "model": "m",
                        "condition": "baseline",
                        "scenario": "net-evpn-vxlan-fabric",
                        "type": "descriptive",
                        "text": "این ابزار ممکن است پکت‌ها را به صورت یکپارچه جابجا کند.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (out / "raw" / "docs" / "m__skill__net-evpn-vxlan-fabric__r1.json").write_text(
                json.dumps(
                    {
                        "model": "m",
                        "condition": "skill",
                        "scenario": "net-evpn-vxlan-fabric",
                        "type": "descriptive",
                        "text": "این تغییر ممکن است نشست EVPN و Anycast Gateway را چند ثانیه قطع کند.",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            summary, md = rab.aggregate_and_report(
                out,
                net_scen,
                preferred_models=["m"],
                lint_config=net_cfg,
                lint_config_label="examples/dictionaries/networking.simple-persian.json",
            )
            self.assertEqual(summary["docs"]["models"][0]["skill_viol_per_100w"], 0.0)
            self.assertEqual(summary["docs"]["categories"]["baseline"]["preferred_term"], 1)
            self.assertIn("examples/dictionaries/networking.simple-persian.json", md)


if __name__ == "__main__":
    unittest.main(verbosity=2)
