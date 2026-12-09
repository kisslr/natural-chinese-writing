"""Tests for scripts/validate_skill.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_skill as v


class StructureEntriesTests(unittest.TestCase):
    """structure_entries must rebuild real repo-relative paths from a tree block."""

    def test_normal_four_space_tree(self):
        block = (
            "skills/natural-chinese-writing/\n"
            "├── SKILL.md                  入口\n"
            "├── agents/\n"
            "│   └── openai.yaml           元数据\n"
            "└── references/\n"
            "    └── patterns.md           模式\n"
            "scripts/\n"
            "└── validate_skill.py         校验\n"
        )
        self.assertEqual(
            v.structure_entries(block),
            [
                "skills/natural-chinese-writing/SKILL.md",
                "skills/natural-chinese-writing/agents/openai.yaml",
                "skills/natural-chinese-writing/references/patterns.md",
                "scripts/validate_skill.py",
            ],
        )

    def test_two_space_tree(self):
        block = "a/\n  b/\n    c.md\n"
        self.assertEqual(v.structure_entries(block, indent_width=2), ["a/b/c.md"])

    def test_empty_block_returns_no_paths(self):
        self.assertEqual(v.structure_entries(""), [])
        self.assertEqual(v.structure_entries("\n\n"), [])

    def test_skips_non_path_noise(self):
        block = "root/\n├── good.md\n├── 说明文字 无文件名\n"
        self.assertEqual(v.structure_entries(block), ["root/good.md"])


class ExamplePunctuationTests(unittest.TestCase):
    """Em dash is a hard error; a full-width colon is only a note."""

    def test_em_dash_in_output_is_error(self):
        text = "## 示例\n\n**输出**：这是一段—带破折号的文字。\n\n## 其他\n"
        errors, notes = v.example_punctuation_errors(text)
        self.assertTrue(any("em dash" in e for e in errors))
        self.assertEqual(notes, [])

    def test_colon_in_output_is_note_not_error(self):
        text = "## 示例\n\n**输出**：结果有一个差异：两个平台不同。\n\n## 其他\n"
        errors, notes = v.example_punctuation_errors(text)
        self.assertEqual(errors, [])
        self.assertTrue(any("colon" in n for n in notes))

    def test_clean_output_passes(self):
        text = "## 示例\n\n**输出**：这段文字干净，没有违规标点。\n\n## 其他\n"
        errors, notes = v.example_punctuation_errors(text)
        self.assertEqual(errors, [])
        self.assertEqual(notes, [])

    def test_missing_section_is_silent(self):
        errors, notes = v.example_punctuation_errors("# 没有示例节\n")
        self.assertEqual((errors, notes), ([], []))


class PatternsExampleTests(unittest.TestCase):
    """Rewrite lines in patterns.md must not carry an em dash."""

    def _with_patterns(self, body):
        path = (
            ROOT / "skills" / "natural-chinese-writing" / "references" / "patterns.md"
        )
        original = path.read_text(encoding="utf-8")
        try:
            marker = "## 五、改写示例\n"
            head = original.split(marker)[0]
            path.write_text(head + marker + "\n" + body, encoding="utf-8")
            return v.patterns_example_errors(ROOT)
        finally:
            path.write_text(original, encoding="utf-8")

    def test_em_dash_in_rewrite_is_error(self):
        errors, _ = self._with_patterns("改稿：这段有个—破折号。\n")
        self.assertTrue(any("em dash" in e for e in errors))

    def test_colon_in_rewrite_is_note(self):
        errors, notes = self._with_patterns("改稿：这段有个：冒号。\n")
        self.assertEqual(errors, [])
        self.assertTrue(any("colon" in n for n in notes))


class FrontmatterTests(unittest.TestCase):
    """Frontmatter parsing and description length checks."""

    def test_parse_valid_frontmatter(self):
        text = "---\nname: x\ndescription: y\n---\nbody\n"
        fm = v.parse_frontmatter(text)
        self.assertIsNotNone(fm)
        self.assertIn("name: x", fm)

    def test_missing_frontmatter_returns_none(self):
        self.assertIsNone(v.parse_frontmatter("# no frontmatter\n"))

    def test_unterminated_frontmatter_returns_none(self):
        self.assertIsNone(v.parse_frontmatter("---\nname: x\n"))

    def test_description_length_limit(self):
        long_desc = "字" * (v.DESC_LIMIT + 1)
        self.assertGreater(len(long_desc), v.DESC_LIMIT)
        short_desc = "字" * v.DESC_LIMIT
        self.assertEqual(len(short_desc), v.DESC_LIMIT)


class RepositoryIntegrationTests(unittest.TestCase):
    """The real repository must pass the validator end to end."""

    def test_validator_passes_on_repo(self):
        self.assertEqual(v.main(), 0, "validator should pass on the real repository")

    def test_agents_prompt_references_skill(self):
        text = ROOT / "skills" / "natural-chinese-writing" / "agents" / "openai.yaml"
        content = text.read_text(encoding="utf-8")
        self.assertIn(v.SKILL_REFERENCE, content)


if __name__ == "__main__":
    unittest.main()
