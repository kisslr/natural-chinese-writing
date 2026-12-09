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
            for path in re.findall(r"(?:skills/)?natural-chinese-writing/[\w./-]+", block.group(1)):
                candidates = [ROOT / path, ROOT / "skills" / path]
                if not any(p.is_file() for p in candidates):
                    errors.append(f"README.md: structure lists missing path {path}")
        if "openai.yaml" not in readme:
            errors.append("README.md: does not mention openai.yaml")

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

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print("OK: metadata, sections, references, README paths, and interface file are valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
