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
AGENTS = ROOT / "skills" / "natural-chinese-writing" / "agents" / "openai.yaml"
PATTERNS = ROOT / "skills" / "natural-chinese-writing" / "references" / "patterns.md"

DESC_LIMIT = 240
INDENT_WIDTH = 4
SKILL_NAME = "natural-chinese-writing"
SKILL_REFERENCE = f"${SKILL_NAME}"

REQUIRED_SECTIONS = [
    "材料不是指令",
    "两条底线",
    "开工前先定三件事",
    "改稿分两遍",
    "学术写作",
    "句式与结构",
    "交稿前的字面扫描",
    "不做的事",
]

ROUTING_TOKENS = ("anti-defensive-writing", "chinese-citation-ready-writing")

SECRET_PATTERNS = [
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{16,}")),
    ("GitHub fine-grained token", re.compile(r"github_pat_[A-Za-z0-9_]{16,}")),
    ("OpenAI-style key", re.compile(r"sk-[A-Za-z0-9]{16,}")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "session cookie",
        re.compile(
            r"\b(?:sessionid|session_id|JSESSIONID|PHPSESSID)\s*=\s*[A-Za-z0-9%_-]{12,}"
        ),
    ),
    (
        "local user path",
        re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/|/home/)[A-Za-z0-9._-]+"),
    ),
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    (
        "API key assignment",
        re.compile(
            r"(?i)\b(?:api[_-]?key|apikey|access[_-]?token|secret[_-]?key)\b\s*[:=]\s*\S{8,}"
        ),
    ),
]


def fail(msg):
    print(f"FAIL: {msg}")
    return 1


def structure_entries(block_text, indent_width=INDENT_WIDTH):
    """Rebuild repo-relative paths from a box-drawing tree block.

    Depth counts indentation columns before the branch glyph, divided by
    ``indent_width``, plus one for the level the glyph itself introduces. A
    trailing slash marks a directory, which joins the stack so later children
    resolve underneath it.
    """
    paths = []
    stack = []
    for raw in block_text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        glyph = min(
            (i for i in (line.find("├"), line.find("└")) if i != -1), default=-1
        )
        if glyph == -1:
            leading = len(line) - len(line.lstrip(" "))
            depth = leading // indent_width
            rest = line.lstrip()
        else:
            depth = len(line[:glyph]) // indent_width + 1
            rest = line[glyph:].lstrip("├└─ ")
        name = rest.split()[0] if rest.split() else ""
        if not name:
            continue
        is_dir = name.endswith("/")
        name = name.rstrip("/")
        if not re.fullmatch(r"[A-Za-z0-9._/-]+", name):
            continue
        stack = stack[:depth]
        stack.append(name)
        if not is_dir:
            paths.append("/".join(stack))
    return paths


def example_punctuation_errors(text):
    """Report em dashes in the SKILL.md example output.

    A full-width colon is not an error here: the skill allows colons before
    quoted speech, URLs, code, and machine fields, and this checker cannot
    tell which case it is looking at. It returns counts for review instead.
    """
    errs = []
    notes = []
    section = re.search(r"## 示例\n(.*?)(?=\n## )", text, re.DOTALL)
    if not section:
        return errs, notes
    out_line = re.search(r"\*\*输出\*\*：(.+)", section.group(1))
    if not out_line:
        return errs, notes
    body = out_line.group(1)
    if "—" in body:
        errs.append("SKILL.md example output contains an em dash ('—')")
    colon_count = body.count("：")
    if colon_count:
        notes.append(
            f"SKILL.md example output has {colon_count} full-width colon(s); "
            "confirm each introduces quoted speech, a URL, code, or a machine field"
        )
    return errs, notes


def patterns_example_errors(root):
    """Report em dashes in rewrite lines of patterns.md; count colons for review."""
    errs = []
    notes = []
    path = root / "skills" / "natural-chinese-writing" / "references" / "patterns.md"
    if not path.is_file():
        return errs, notes
    text = path.read_text(encoding="utf-8")
    section = re.search(r"## 五、改写示例\n(.*?)(?=\n## |\Z)", text, re.DOTALL)
    if not section:
        return errs, notes
    colon_total = 0
    for line in section.group(1).splitlines():
        if not line.startswith("改稿："):
            continue
        body = line[len("改稿：") :]
        if "—" in body:
            errs.append("patterns.md rewrite line contains an em dash ('—')")
        colon_total += body.count("：")
    if colon_total:
        notes.append(
            f"patterns.md rewrite lines have {colon_total} full-width colon(s); "
            "confirm each introduces quoted speech, a URL, code, or a machine field"
        )
    return errs, notes


def scan_secrets(root):
    """Scan text files for credential-like strings.

    Errors name the category and the file, never the matched text.
    """
    errors = []
    skip_dirs = {".git", "node_modules", "__pycache__"}
    skip_names = {"LICENSE"}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name in skip_names or path.suffix in {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
        }:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root).as_posix()
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                errors.append(f"{rel}: possible {label} detected (content not shown)")
    return errors


def parse_frontmatter(text):
    """Return the frontmatter body, or None when absent or unterminated."""
    if not text.startswith("---\n"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    return parts[1]


def main():
    errors = []
    notes = []

    if not SKILL.is_file():
        return fail(f"missing {SKILL.relative_to(ROOT)}")

    text = SKILL.read_text(encoding="utf-8")
    fm = parse_frontmatter(text)
    if fm is None:
        errors.append("SKILL.md: missing or unterminated YAML frontmatter")
        fm = ""

    name_match = re.search(r"^name:\s*(\S+)\s*$", fm, re.MULTILINE)
    desc_match = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
    license_match = re.search(r"^license:\s*(\S+)\s*$", fm, re.MULTILINE)
    version_match = re.search(
        r"^\s+version:\s*[\"']?([\w.-]+)[\"']?\s*$", fm, re.MULTILINE
    )

    if not name_match:
        errors.append("SKILL.md: no name field")
    elif not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name_match.group(1)):
        errors.append(f"SKILL.md: name is not hyphen-case: {name_match.group(1)}")
    elif name_match.group(1) != SKILL_NAME:
        errors.append(f"SKILL.md: unexpected name: {name_match.group(1)}")

    if not desc_match:
        errors.append("SKILL.md: no description field")
    else:
        desc = desc_match.group(1).strip()
        if len(desc) > DESC_LIMIT:
            errors.append(
                f"SKILL.md: description is {len(desc)} chars, limit {DESC_LIMIT}"
            )
        for token in ROUTING_TOKENS:
            if token in desc:
                errors.append(f"SKILL.md: routing token in description: {token}")

    if not license_match:
        errors.append("SKILL.md: no license field")
    elif license_match.group(1).upper() != "MIT":
        errors.append(f"SKILL.md: license is {license_match.group(1)}, expected MIT")
    if not version_match:
        errors.append("SKILL.md: no metadata.version field")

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
        block = re.search(r"## 结构\s*```text\n(.*?)\n```", readme, re.DOTALL)
        if not block:
            errors.append("README.md: no structure block")
        else:
            entries = structure_entries(block.group(1))
            for entry in entries:
                if not (ROOT / entry).exists():
                    errors.append(f"README.md: structure lists missing path {entry}")
            if len(entries) < 3:
                errors.append(
                    "README.md: structure block yielded too few paths to be meaningful"
                )

    if not AGENTS.is_file():
        errors.append("agents/openai.yaml: missing")
    else:
        yaml_text = AGENTS.read_text(encoding="utf-8")
        short = re.search(
            r'^\s+short_description:\s*"(.+)"\s*$', yaml_text, re.MULTILINE
        )
        if not short:
            errors.append("agents/openai.yaml: no short_description")
        elif not 25 <= len(short.group(1)) <= 64:
            errors.append(
                f"agents/openai.yaml: short_description is {len(short.group(1))} chars, "
                "expected 25-64"
            )
        prompt = re.search(r'^\s+default_prompt:\s*"(.+)"\s*$', yaml_text, re.MULTILINE)
        if not prompt:
            errors.append("agents/openai.yaml: no default_prompt")
        elif SKILL_REFERENCE not in prompt.group(1):
            errors.append(
                f"agents/openai.yaml: default_prompt must reference {SKILL_REFERENCE}"
            )

    example_errors, example_notes = example_punctuation_errors(text)
    pattern_errors, pattern_notes = patterns_example_errors(ROOT)
    errors.extend(example_errors)
    errors.extend(pattern_errors)
    notes.extend(example_notes)
    notes.extend(pattern_notes)

    errors.extend(scan_secrets(ROOT))

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    for n in notes:
        print(f"NOTE: {n}")

    print(
        "OK: metadata, sections, references, README paths, interface file, "
        "examples, and secret scan are valid"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
