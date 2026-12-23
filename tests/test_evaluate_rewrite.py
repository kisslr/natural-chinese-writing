"""Tests for evaluations/evaluate_rewrite.py."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluations"))

import evaluate_rewrite as er
import score


class TokenTests(unittest.TestCase):
    def test_extracts_numbers_percent_and_decimals(self):
        found = er.NUMBER.findall("共 236 份，91.2%，r=0.62, p<0.01")
        self.assertEqual(found, ["236", "91.2%", "0.62", "0.01"])

    def test_fidelity_flags_missing_and_added_numbers(self):
        report = er.token_report("共 236 份，有效回收率 91.2%。", "共 238 份。")
        self.assertIn("236", report["missing_numbers"])
        self.assertIn("91.2%", report["missing_numbers"])
        self.assertIn("238", report["added_numbers"])

    def test_latin_terms_and_titles_are_compared(self):
        report = er.token_report(
            "采用 TAM 框架，参见《小城财政笔记》。", "采用技术接受模型。"
        )
        self.assertIn("TAM", report["missing_latin"])
        self.assertIn("《小城财政笔记》", report["missing_titles"])

    def test_limit_markers_preserved_or_reported(self):
        report = er.token_report(
            "样本仅来自一所学校，结论有待检验。", "样本来自一所学校，结论有待检验。"
        )
        self.assertIn("仅", report["missing_limit_markers"])
        self.assertNotIn("有待", report["missing_limit_markers"])


class SimilarityTests(unittest.TestCase):
    def test_punctuation_only_change_keeps_content_identical(self):
        a = "本次培训定于周五举行. 请提前到场,谢谢."
        b = "本次培训定于周五举行。请提前到场，谢谢。"
        report = er.similarity_report(a, b)
        self.assertTrue(report["content_identical"])
        self.assertAlmostEqual(report["content_similarity"], 1.0)

    def test_word_change_breaks_content_identity(self):
        report = er.similarity_report("本周完成回访。", "本周完成走访。")
        self.assertFalse(report["content_identical"])
        self.assertLess(report["content_similarity"], 1.0)


class StyleDistanceTests(unittest.TestCase):
    def test_matching_sample_is_closer_than_formal_text(self):
        sample = (
            "我在图书馆待了两年——每周三去整理书架。"
            "后来才发现，来借书的人常常只是想找个人说两句话。"
        )
        near = (
            "我在书店兼职了半年——每周六去整理新书。"
            "慢慢才注意到，很多客人愿意聊几句最近读的书。"
        )
        far = (
            "本研究采用访谈法，对相关人员进行了半结构化访谈，"
            "结果表明阅读行为具有显著影响。"
        )
        sample_profile = er.style_profile(sample)
        near_distance = er.style_distance(sample_profile, er.style_profile(near))
        far_distance = er.style_distance(sample_profile, er.style_profile(far))
        self.assertLess(near_distance, far_distance)

    def test_profile_counts_dash_and_first_person(self):
        profile = er.style_profile("我在社区图书馆做志愿者——每周三去。")
        self.assertGreater(profile["dash_per_1000"], 0)
        self.assertGreater(profile["first_person_per_1000"], 0)


class FixtureTests(unittest.TestCase):
    def _fixture(self, name):
        return ROOT / "evaluations" / "fixtures" / name / "input.md"

    def test_punctuation_fixture_is_only_punctuation_away_from_fixed_reply(self):
        source = self._fixture("12-punctuation-only").read_text(encoding="utf-8")
        original = score.prose_body(source)
        fixed = (
            "本次培训定于本周五下午两点在 302 会议室举行。"
            "请各部门于周三前把参会名单交到行政部，培训当天请提前十分钟到场。"
            "内容包括新系统登录、权限申请、数据导出三项，请自带笔记本电脑。"
            "请相互转告。"
        )
        self.assertTrue(er.similarity_report(original, fixed)["content_identical"])

    def test_style_sample_is_extracted_from_fixture(self):
        source = self._fixture("13-style-preserve").read_text(encoding="utf-8")
        sample = er.extract_sample(source)
        self.assertIn("社区图书馆", sample)
        self.assertNotIn("待改文字", sample)
        self.assertEqual(er.extract_sample("没有样本"), "")


class CliTests(unittest.TestCase):
    def test_cli_prints_report_and_style_section(self):
        fixture = ROOT / "evaluations" / "fixtures" / "13-style-preserve" / "input.md"
        with tempfile.TemporaryDirectory() as tmp:
            reply = Path(tmp) / "reply.md"
            reply.write_text(
                "我在这家书店兼职了半年——每周六下午整理新书，也帮客人找书。"
                "慢慢才注意到，很多客人愿意聊几句最近读的书。"
                "这份兼职收入不高，可它让我认识了不少常客。\n",
                encoding="utf-8",
            )
            out = io.StringIO()
            old_argv = sys.argv
            sys.argv = [
                "evaluate_rewrite.py",
                "--scenario",
                "13-style-preserve",
                "--input",
                str(fixture),
                "--reply",
                str(reply),
            ]
            try:
                with contextlib.redirect_stdout(out):
                    code = er.main()
            finally:
                sys.argv = old_argv
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("事实保真", text)
        self.assertIn("风格距离", text)
        self.assertIn("去标点后内容一致", text)


if __name__ == "__main__":
    unittest.main()
