"""Tests for evaluations/score.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluations"))

import score


class ProseBodyTests(unittest.TestCase):
    """Fixture headers must not count toward the source length."""

    def test_splits_on_divider(self):
        text = "# 标题\n\n说明文字\n\n---\n\n正文内容\n"
        self.assertIn("正文内容", score.prose_body(text))
        self.assertNotIn("说明文字", score.prose_body(text))

    def test_no_divider_returns_whole_text(self):
        text = "只有正文，没有分隔线。"
        self.assertEqual(score.prose_body(text), text)


class HanCountTests(unittest.TestCase):
    def test_counts_only_han(self):
        self.assertEqual(score.han_count("中文 abc 123 ，。"), 2)

    def test_strips_code_and_quotes(self):
        text = "正文`code`「引号」```\nfenced\n```"
        self.assertEqual(score.han_count(score.strip_code_and_quotes(text)), 2)


class RhythmTests(unittest.TestCase):
    """The three conditions must match the wording in SKILL.md."""

    def test_same_band_fires(self):
        # 13, 14, 15, 16 all fall in 10-15 or 15-20? 13//5=2, 14//5=2,
        # 15//5=3, 16//5=3 -> two bands, so this must NOT fire.
        hits = score.rhythm_hits([13, 14, 15, 16], [0, 0, 0, 0])
        self.assertFalse(any(h[0] == "same band" for h in hits))

    def test_same_band_fires_when_truly_in_one_band(self):
        hits = score.rhythm_hits([11, 12, 13, 14], [0, 0, 0, 0])
        self.assertTrue(any(h[0] == "same band" for h in hits))

    def test_small_delta_fires(self):
        hits = score.rhythm_hits([20, 24, 28, 32], [0, 0, 0, 0])
        self.assertTrue(any(h[0] == "small delta" for h in hits))

    def test_comma_heavy_fires(self):
        hits = score.rhythm_hits([40, 41, 42, 43], [3, 4, 3, 5])
        self.assertTrue(any(h[0] == "comma heavy" for h in hits))

    def test_varied_text_passes(self):
        hits = score.rhythm_hits([5, 28, 12, 40, 7], [0, 1, 0, 2, 0])
        self.assertEqual(hits, [])


class WordListTests(unittest.TestCase):
    """The scorer must not be stricter than the skill's own pattern list.

    Every signpost and reversal the scorer counts has to appear in
    references/patterns.md or SKILL.md. Otherwise the script flags prose the
    skill itself permits, and the numbers stop meaning anything.
    """

    def _sources(self):
        patterns = (
            ROOT / "skills" / "natural-chinese-writing" / "references" / "patterns.md"
        ).read_text(encoding="utf-8")
        skill = (ROOT / "skills" / "natural-chinese-writing" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        return patterns, skill

    def test_signposts_come_from_the_skill(self):
        patterns, skill = self._sources()
        missing = [w for w in score.SIGNPOSTS if w not in patterns and w not in skill]
        self.assertEqual(missing, [], f"signposts not defined by the skill: {missing}")

    def test_reversals_come_from_the_skill(self):
        patterns, skill = self._sources()
        missing = [w for w in score.REVERSALS if w not in patterns and w not in skill]
        self.assertEqual(missing, [], f"reversals not defined by the skill: {missing}")


class ColonTests(unittest.TestCase):
    def test_url_colon_is_exception(self):
        _allowed, suspicious = score.colon_report("参见 https://example.com/a")
        self.assertEqual(suspicious, 0)

    def test_time_colon_is_exception(self):
        _allowed, suspicious = score.colon_report("会议在 10:30 开始")
        self.assertEqual(suspicious, 0)

    def test_plain_colon_is_suspicious(self):
        _allowed, suspicious = score.colon_report("结果是：他赢了")
        self.assertEqual(suspicious, 1)


class EmDashTests(unittest.TestCase):
    def test_counts_em_dashes(self):
        self.assertEqual("a—b——c".count("—"), 3)


if __name__ == "__main__":
    unittest.main()
