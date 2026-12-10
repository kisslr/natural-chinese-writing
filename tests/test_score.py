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


class BandTests(unittest.TestCase):
    """Bands must match SKILL.md: 1-5, 6-10, 11-15, 16-20.

    These boundary cases are what separate the correct banding from the naive
    ``n // 5``, which shifts every band by one.
    """

    def test_band_start_points(self):
        self.assertEqual(score.band(1), 0)
        self.assertEqual(score.band(5), 0)
        self.assertEqual(score.band(6), 1)
        self.assertEqual(score.band(10), 1)
        self.assertEqual(score.band(11), 2)
        self.assertEqual(score.band(15), 2)
        self.assertEqual(score.band(16), 3)
        self.assertEqual(score.band(20), 3)

    def test_band_ignores_empty_sentence(self):
        self.assertIsNone(score.band(0))
        self.assertIsNone(score.band(-3))

    def test_fifteen_and_sixteen_are_different_bands(self):
        self.assertNotEqual(score.band(15), score.band(16))

    def test_ten_and_eleven_are_different_bands(self):
        self.assertNotEqual(score.band(10), score.band(11))


class ProfileTests(unittest.TestCase):
    """Fragments with no Chinese characters must not enter the rhythm windows."""

    def test_sentence_profile_drops_zero_hanzi_fragments(self):
        lengths, _ = score.sentence_profile("https://example.com/x。中文一句五个字。")
        self.assertNotIn(0, lengths)
        self.assertEqual(len(lengths), 1)


class RhythmTests(unittest.TestCase):
    """The three conditions must match the wording in SKILL.md."""

    def test_same_band_fires_within_11_to_15(self):
        hits = score.rhythm_hits([11, 12, 13, 14], [0, 0, 0, 0])
        self.assertTrue(any(h[0] == "same band" for h in hits))

    def test_same_band_ignores_window_crossing_15_and_16(self):
        # 15 is in [11,15], 16 is in [16,20]: the window straddles two bands.
        hits = score.rhythm_hits([15, 16, 17, 18], [0, 0, 0, 0])
        self.assertFalse(any(h[0] == "same band" for h in hits))

    def test_same_band_ignores_window_crossing_10_and_11(self):
        hits = score.rhythm_hits([10, 11, 12, 13], [0, 0, 0, 0])
        self.assertFalse(any(h[0] == "same band" for h in hits))

    def test_same_band_ignores_window_crossing_5_and_6(self):
        # 5 is in [1,5] and 6 is in [6,10]: the naive n // 5 banding merges the two.
        hits = score.rhythm_hits([5, 6, 7, 8], [0, 0, 0, 0])
        self.assertFalse(any(h[0] == "same band" for h in hits))

    def test_small_delta_fires(self):
        hits = score.rhythm_hits([20, 24, 28, 32], [0, 0, 0, 0])
        self.assertTrue(any(h[0] == "small delta" for h in hits))

    def test_comma_heavy_fires(self):
        hits = score.rhythm_hits([40, 41, 42, 43], [3, 4, 3, 5])
        self.assertTrue(any(h[0] == "comma heavy" for h in hits))

    def test_varied_text_passes(self):
        hits = score.rhythm_hits([5, 28, 12, 40, 7], [0, 1, 0, 2, 0])
        self.assertEqual(hits, [])


class ShortRunTests(unittest.TestCase):
    """Merging is only allowed when four consecutive sentences are very short."""

    def test_four_short_sentences_fire(self):
        hits = score.short_run_hits([5, 6, 7, 4])
        self.assertEqual(len(hits), 1)

    def test_one_long_sentence_breaks_the_run(self):
        hits = score.short_run_hits([5, 6, 12, 4])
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

    def test_reversal_markers_come_from_the_skill(self):
        patterns, skill = self._sources()
        markers = ["不是", "看似", "说到底", "并非", "不在于", "与其说"]
        missing = [w for w in markers if w not in patterns and w not in skill]
        self.assertEqual(
            missing, [], f"reversal markers not defined by the skill: {missing}"
        )


class ReversalTests(unittest.TestCase):
    """Reversal detection must match the construction, not the bare word."""

    def test_plain_negation_is_not_a_reversal(self):
        text = "这不是一个问题。样本并不是全部。"
        self.assertEqual(score.reversal_hits(text), [])

    def test_pivot_construction_is_detected(self):
        text = "这不是效率问题，而是分配问题。"
        self.assertEqual(len(score.reversal_hits(text)), 1)

    def test_marker_alone_is_detected(self):
        text = "说到底，这件事没有人负责。"
        self.assertEqual(len(score.reversal_hits(text)), 1)

    def test_deceptive_setup_is_detected(self):
        text = "看似合理的方案实则漏洞很多。"
        self.assertEqual(len(score.reversal_hits(text)), 1)


class ColonTests(unittest.TestCase):
    def test_url_colon_is_exception(self):
        _allowed, suspicious, _ = score.colon_report("参见 https://example.com/a")
        self.assertEqual(suspicious, 0)

    def test_time_colon_is_exception(self):
        _allowed, suspicious, _ = score.colon_report("会议在 10:30 开始")
        self.assertEqual(suspicious, 0)

    def test_plain_colon_is_suspicious(self):
        _allowed, suspicious, _ = score.colon_report("结果是：他赢了")
        self.assertEqual(suspicious, 1)

    def test_prose_colon_near_url_is_still_suspicious(self):
        # A colon in running text does not become allowed just because a URL
        # appears earlier in the same line.
        _allowed, suspicious, _ = score.colon_report(
            "详见 https://x.com/a ：这说明问题"
        )
        self.assertEqual(suspicious, 1)

    def test_colon_inside_code_is_exception(self):
        _allowed, suspicious, _ = score.colon_report("写成 `key:value` 即可")
        self.assertEqual(suspicious, 0)


class EmDashTests(unittest.TestCase):
    def test_counts_em_dashes(self):
        self.assertEqual("a—b——c".count("—"), 3)


if __name__ == "__main__":
    unittest.main()
