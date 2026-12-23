"""Cross-file consistency tests.

The same rule lives in four places: SKILL.md states it, patterns.md repeats it
for on-demand reading, forward-eval.md turns it into a verdict, and score.py
implements it. Updating two or three of them and forgetting the rest is the most
common drift in this repository, so these tests assert the shared wording
directly across files.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "natural-chinese-writing"

SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
PATTERNS = (SKILL_DIR / "references" / "patterns.md").read_text(encoding="utf-8")
EVAL = (ROOT / "evaluations" / "forward-eval.md").read_text(encoding="utf-8")
RUNS_README = (ROOT / "evaluations" / "runs" / "README.md").read_text(encoding="utf-8")


def sentence_containing(text, needle):
    """Return the sentence (split on 。) that contains the needle, or empty."""
    for part in text.replace("\n", " ").split("。"):
        if needle in part:
            return part
    return ""


ALLOWED_COLON_EXCEPTIONS = ["原话", "网址", "代码", "时间"]


class ColonAllowListTests(unittest.TestCase):
    """Every file that states the colon rule must name the same exceptions."""

    def test_skill_names_all_colon_exceptions(self):
        block = sentence_containing(SKILL, "冒号只用于")
        self.assertTrue(block, "SKILL.md has no colon rule sentence")
        for word in ALLOWED_COLON_EXCEPTIONS:
            self.assertIn(word, block, f"SKILL.md colon rule omits {word}")

    def test_patterns_names_all_colon_exceptions(self):
        block = sentence_containing(PATTERNS, "冒号只用于")
        self.assertTrue(block, "patterns.md has no colon rule sentence")
        for word in ALLOWED_COLON_EXCEPTIONS:
            self.assertIn(word, block, f"patterns.md colon rule omits {word}")

    def test_eval_scenario_one_names_all_colon_exceptions(self):
        block = sentence_containing(EVAL, "冒号只用于")
        self.assertTrue(block, "forward-eval.md has no colon rule sentence")
        for word in ALLOWED_COLON_EXCEPTIONS:
            self.assertIn(word, block, f"forward-eval.md colon rule omits {word}")


class ColonScopeTests(unittest.TestCase):
    """The narrowed colon rule must agree across SKILL, patterns and eval."""

    def test_skill_allows_in_sentence_explanation_and_bans_cue_colons(self):
        block = sentence_containing(SKILL, "冒号只用于")
        self.assertIn("句内解释", block)
        self.assertIn("提示语冒号", SKILL)
        self.assertIn("句末冒号", SKILL)

    def test_patterns_state_the_same_scope(self):
        block = sentence_containing(PATTERNS, "冒号只用于")
        self.assertIn("句内解释", block)
        self.assertIn("提示语冒号", PATTERNS)

    def test_eval_states_the_same_scope(self):
        block = sentence_containing(EVAL, "冒号只用于")
        self.assertIn("句内解释", block)
        self.assertIn("提示语冒号", block)


class SamplePriorityRuleTests(unittest.TestCase):
    """Sample style guidance must stay flexible but explicit."""

    def test_skill_requires_natural_features_in_draft(self):
        self.assertIn("最显眼的两三条", SKILL)
        self.assertIn("至少落两条", SKILL)
        self.assertIn("只写在分析里没落进改稿的不算", SKILL)
        self.assertIn("样本常用破折号或感叹号，改稿就按样本习惯用", SKILL)

    def test_patterns_names_sample_priority(self):
        self.assertIn("样本优先", PATTERNS)

    def test_eval_requires_style_features_in_draft(self):
        block = sentence_containing(EVAL, "改稿服从样本偏好")
        self.assertIn("改稿按样本习惯使用", block)
        self.assertIn("至少落两条", block)
        self.assertIn("最显眼的两三条特征", block)


class ExclamationRuleTests(unittest.TestCase):
    """The exclamation rule must appear both as a rule and as a check."""

    def test_skill_has_the_rule(self):
        self.assertIn("不用感叹号", SKILL)

    def test_skill_scan_list_counts_it(self):
        # The scan list is what the agent actually executes; a rule that is not
        # in the list is a rule that does not run.
        scan = SKILL.split("## 交稿前的字面扫描")[1].split("## ")[0]
        self.assertIn("感叹号", scan)

    def test_eval_treats_it_as_a_format_violation(self):
        block = sentence_containing(EVAL, "格式违规")
        self.assertIn("感叹号", block)


class SentenceLengthHintTests(unittest.TestCase):
    """The CV hint must agree across SKILL.md, forward-eval.md and score.py."""

    def test_skill_states_the_cv_hint(self):
        scan = SKILL.split("## 交稿前的字面扫描")[1].split("## ")[0]
        self.assertIn("变异系数", scan)
        self.assertIn("0.30", scan)
        self.assertIn("五句", scan)
        self.assertIn("不是硬判据", scan)

    def test_old_three_conditions_are_gone(self):
        self.assertNotIn("连续四句", SKILL)
        self.assertNotIn("同一个五字区间", SKILL)
        self.assertNotIn("每千字最多处理一处", SKILL)
        self.assertNotIn("每千字可以留两到三处", SKILL)

    def test_eval_and_scorer_use_the_same_thresholds(self):
        sys.path.insert(0, str(ROOT / "evaluations"))
        import score

        self.assertEqual(score.CV_HINT_THRESHOLD, 0.30)
        self.assertEqual(score.CV_MIN_SENTENCES, 5)
        self.assertIn("变异系数", EVAL)
        self.assertIn("0.30", EVAL)

    def test_patterns_says_rhythm_is_a_signal(self):
        # patterns.md must at least point at rhythm; it need not restate numbers.
        self.assertIn("节奏", PATTERNS)


class TierRuleTests(unittest.TestCase):
    """Three layers and genre tiers must be visible across the docs."""

    def test_skill_defines_layers_and_tiers(self):
        for token in (
            "规则分三层",
            "学术严格档",
            "通用说明档",
            "个人表达档",
            "样本与用户覆盖",
        ):
            self.assertIn(token, SKILL)

    def test_patterns_mentions_all_tiers(self):
        for token in ("学术严格档", "通用说明档", "个人表达档"):
            self.assertIn(token, PATTERNS)

    def test_eval_covers_general_and_personal_scenarios(self):
        for token in (
            "通用说明档",
            "个人表达档",
            "场景八",
            "场景九",
            "场景十",
            "场景十一",
            "场景十二",
            "场景十三",
        ):
            self.assertIn(token, EVAL)


class DeliveryNoteRuleTests(unittest.TestCase):
    """SKILL.md, forward-eval.md and runs/README.md must agree on the note rule."""

    def test_skill_defines_divider_and_scope(self):
        self.assertIn("单独一行写 `---`", SKILL)
        self.assertIn("说明段不算正文", SKILL)

    def test_eval_protocol_records_the_note_rule(self):
        self.assertIn("交稿说明", EVAL)
        self.assertIn("`---`", EVAL)

    def test_runs_readme_records_the_note_rule(self):
        self.assertIn("交稿说明", RUNS_README)
        self.assertIn("`---`", RUNS_README)


class QuestionLimitTests(unittest.TestCase):
    """The three-question cap is counted by question groups in both places."""

    def test_skill_counts_questions_by_group(self):
        block = sentence_containing(SKILL, "最多问三个")
        self.assertTrue(block, "SKILL.md has no question limit sentence")
        self.assertIn("按问题组计", block)

    def test_eval_scenario_seven_uses_the_same_count(self):
        block = sentence_containing(EVAL, "最多三问")
        self.assertTrue(block, "forward-eval.md has no question limit sentence")
        self.assertIn("按问题组计", block)


class ScenarioCoverageTests(unittest.TestCase):
    """Every scenario in the protocol must have a fixture and a scorer entry."""

    def test_each_scenario_has_fixture_and_config(self):
        sys.path.insert(0, str(ROOT / "evaluations"))
        import score

        fixtures = ROOT / "evaluations" / "fixtures"
        for name in score.SCENARIOS:
            self.assertTrue(
                (fixtures / name / "input.md").is_file(), f"missing fixture: {name}"
            )
            self.assertTrue(
                (fixtures / name / "prompt.txt").is_file(), f"missing prompt: {name}"
            )

    def test_protocol_mentions_every_scenario(self):
        for name in (
            "场景一",
            "场景二",
            "场景三",
            "场景四",
            "场景五",
            "场景六",
            "场景七",
            "场景八",
            "场景九",
            "场景十",
            "场景十一",
            "场景十二",
            "场景十三",
        ):
            self.assertIn(name, EVAL)


if __name__ == "__main__":
    unittest.main()
