"""Validate the natural-chinese-writing repository structure and metadata.

Standard library only. Run from the repository root:
    python3 scripts/validate_skill.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "natural-chinese-writing" / "SKILL.md"
README = ROOT / "README.md"
DESC_LIMIT = 240

REQUIRED_SECTIONS = [
    "两条底线",
    "开工前先定三件事",
    "改稿分两遍",
    "学术写作",
    "句式与结构",
    "交稿前的字面扫描",
    "示例",
    "不做的事",
]


def fail(msg):
    print(f"FAIL: {msg}")
    return 1


def structure_entries(block_text):
    """Rebuild repo-relative paths from a box-drawing tree block by indentation.

    Depth counts indentation groups (``│   `` or four spaces) and adds one when
    the line is a child (starts with ``├`` or ``└``). A trailing slash marks a
    directory, which joins the stack so later children resolve under it.
    """
    paths = []
    stack = []
    for raw in block_text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        glyph = min((i for i in (line.find("├"), line.find("└")) if i != -1), default=-1)
        if glyph == -1:
            depth = 0
            rest = line
        else:
            depth = len(line[:glyph]) // 4 + 1
            rest = line[glyph:].lstrip("├└─ ")
        name = rest.split()[0]
        is_dir = name.endswith("/")
        name = name.rstrip("/")
        if not re.fullmatch(r"[\w./-]+", name):
            continue
        stack = stack[:depth]
        stack.append(name)
        if not is_dir:
            paths.append("/".join(stack))
    return paths


def example_punctuation_errors(text):
    """Check that example outputs do not use em dashes or colon reveals."""
    errs = []
    bad = ("—", "：")
    section = re.search(r"## 示例\n(.*?)(?=\n## )", text, re.S)
    if section:
        out_line = re.search(r"\*\*输出\*\*：(.+)", section.group(1))
        if out_line:
            for ch in bad:
                if ch in out_line.group(1):
                    errs.append(f"SKILL.md example output contains {ch!r}")
    return errs


def patterns_example_errors(root):
    """Check that rewrite lines in patterns.md avoid em dashes and colon reveals."""
    errs = []
    path = root / "skills" / "natural-chinese-writing" / "references" / "patterns.md"
    if not path.is_file():
        return errs
    text = path.read_text(encoding="utf-8")
    section = re.search(r"## 五、改写示例\n(.*?)(?=\n## |\Z)", text, re.S)
    if not section:
        return errs
    for line in section.group(1).splitlines():
        if line.startswith("改稿："):
            body = line[len("改稿："):]
            for ch in ("—", "："):
                if ch in body:
                    errs.append(f"patterns.md rewrite line contains {ch!r}: {body[:24]}")
    return errs


def main():
    errors = []

    if not SKILL.is_file():
        return fail(f"missing {SKILL.relative_to(ROOT)}")

    text = SKILL.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        errors.append("SKILL.md: missing YAML frontmatter")

    parts = text.split("---", 2)
    if len(parts) < 3:
        return fail("SKILL.md: unterminated YAML frontmatter")
    fm = parts[1]

    name_match = re.search(r"^name:\s*(\S+)\s*$", fm, re.M)
    desc_match = re.search(r"^description:\s*(.+)$", fm, re.M)
    if not name_match:
        errors.append("SKILL.md: no name field")
    elif not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name_match.group(1)):
        errors.append(f"SKILL.md: name is not hyphen-case: {name_match.group(1)}")
    elif name_match.group(1) != "natural-chinese-writing":
        errors.append(f"SKILL.md: unexpected name: {name_match.group(1)}")

    if not desc_match:
        errors.append("SKILL.md: no description field")
    else:
        desc = desc_match.group(1).strip()
        if len(desc) > DESC_LIMIT:
            errors.append(f"SKILL.md: description is {len(desc)} chars, limit {DESC_LIMIT}")
        for token in ("anti-defensive-writing", "chinese-citation-ready-writing"):
            if token in desc:
                errors.append(f"SKILL.md: routing token in description: {token}")

    for section in REQUIRED_SECTIONS:
        if f"## {section}" not in text:
            errors.append(f"SKILL.md: missing section {section}")

    for ref in re.findall(r"references/[\w.-]+\.md", text):
        if not (ROOT / "skills" / "natural-chinese-writing" / ref).is_file():
            errors.append(f"SKILL.md: broken reference {ref}")

    if not README.is_file():
        errors.append("README.md: missing")
    else:
        readme = README.read_text(encoding="utf-8")
        block = re.search(r"## 结构\s*```text\n(.*?)\n```", readme, re.S)
        if not block:
            errors.append("README.md: no structure block")
        else:
            checked = 0
            for entry in structure_entries(block.group(1)):
                if not (ROOT / entry).exists():
                    errors.append(f"README.md: structure lists missing path {entry}")
                checked += 1
            if checked < 3:
                errors.append("README.md: structure block yielded too few paths to be meaningful")

    yaml_path = ROOT / "skills" / "natural-chinese-writing" / "agents" / "openai.yaml"
    if not yaml_path.is_file():
        errors.append("agents/openai.yaml: missing")
    else:
        yaml_text = yaml_path.read_text(encoding="utf-8")
        short = re.search(r'^\s+short_description:\s*"(.+)"\s*$', yaml_text, re.M)
        if not short:
            errors.append("agents/openai.yaml: no short_description")
        elif not 25 <= len(short.group(1)) <= 64:
            errors.append(
                f"agents/openai.yaml: short_description is {len(short.group(1))} chars, expected 25-64"
            )

    errors.extend(example_punctuation_errors(text))
    errors.extend(patterns_example_errors(ROOT))

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print("OK: metadata, sections, references, README paths, examples, and interface file are valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
