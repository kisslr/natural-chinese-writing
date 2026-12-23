"""Deterministic quality proxies for an original/rewrite pair.

The forward evaluation checks rule compliance; this script adds cheap,
reproducible proxies for the things human reviewers usually look at:

- factual tokens: numbers, Latin terms, book titles, qualifier markers;
- edit similarity and punctuation-only similarity;
- sentence-length profile and a heuristic style distance when a writing
  sample is available (scenario 04/13).

It does not decide whether a rewrite is good. It reports numbers for a human
or an LLM judge panel to interpret.

Usage:
    python3 evaluations/evaluate_rewrite.py --scenario 11-natural-prose \
        --input evaluations/fixtures/11-natural-prose/input.md \
        --reply evaluations/runs/11-natural-prose/reply.md
"""

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score

NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
LATIN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{1,}")
TITLE = re.compile(r"《[^》\n]+》")
FIRST_PERSON = re.compile(r"我们|我")

# Marker words for limits / hedges worth keeping in view. Presence is reported,
# not treated as pass/fail: removing a defensive hedge can be the right edit.
LIMIT_MARKERS = [
    "可能",
    "在一定程度上",
    "潜在地",
    "某种程度上",
    "仅",
    "只",
    "无法",
    "未",
    "不能",
    "有待",
    "尚",
    "局限",
    "谨慎",
    "不足以",
    "不确定",
    "样本",
]


def strip_punctuation(text):
    """Keep only letters/digits/Han characters; drop punctuation and spaces."""
    return "".join(ch for ch in text if ch.isalnum())


def token_report(original, rewrite):
    """Compare numbers, Latin terms, titles and qualifier markers."""

    def numbers(text):
        return Counter(NUMBER.findall(text))

    def latin(text):
        return Counter(LATIN.findall(text))

    def titles(text):
        return Counter(TITLE.findall(text))

    o_num, r_num = numbers(original), numbers(rewrite)
    o_lat, r_lat = latin(original), latin(rewrite)
    o_tit, r_tit = titles(original), titles(rewrite)
    missing_limits = [m for m in LIMIT_MARKERS if m in original and m not in rewrite]
    return {
        "numbers_original": sorted(o_num.elements()),
        "numbers_rewrite": sorted(r_num.elements()),
        "missing_numbers": sorted((o_num - r_num).elements()),
        "added_numbers": sorted((r_num - o_num).elements()),
        "missing_latin": sorted((o_lat - r_lat).elements()),
        "added_latin": sorted((r_lat - o_lat).elements()),
        "missing_titles": sorted((o_tit - r_tit).elements()),
        "added_titles": sorted((r_tit - o_tit).elements()),
        "missing_limit_markers": missing_limits,
    }


def similarity_report(original, rewrite):
    """Return full-text similarity and punctuation-stripped content check."""
    full = difflib.SequenceMatcher(None, original.strip(), rewrite.strip()).ratio()
    a, b = strip_punctuation(original), strip_punctuation(rewrite)
    content = difflib.SequenceMatcher(None, a, b).ratio() if a or b else 1.0
    return {
        "full_similarity": full,
        "content_similarity": content,
        "content_identical": a == b,
        "content_changed_ratio": 1.0 - content,
    }


def style_profile(text):
    """Quantitative profile used for sample-vs-rewrite style distance."""
    stripped = score.strip_non_prose(text)
    han = max(1, score.han_count(stripped))
    lengths = score.sentence_lengths(stripped)
    variation = score.length_variation(lengths)
    paired_dash, _stray = score.em_dash_report(stripped)
    return {
        "han": han,
        "dash_per_1000": 1000.0 * paired_dash / han,
        "exclaim_per_1000": 1000.0 * stripped.count("！") / han,
        "colon_per_1000": 1000.0 * stripped.count("：") / han,
        "first_person_per_1000": 1000.0 * len(FIRST_PERSON.findall(stripped)) / han,
        "comma_per_1000": 1000.0 * stripped.count("，") / han,
        "sentence_mean": variation["mean"],
        "sentence_cv": variation["cv"],
    }


def style_distance(sample_profile, target_profile):
    """Heuristic distance between two style profiles (0 = same profile).

    Scales are deliberately coarse and documented here so the number is a
    prompt for review, not a scientific measurement.
    """
    scales = [
        ("dash_per_1000", 5.0),
        ("exclaim_per_1000", 5.0),
        ("colon_per_1000", 5.0),
        ("first_person_per_1000", 20.0),
        ("comma_per_1000", 50.0),
        ("sentence_cv", 0.5),
    ]
    parts = [
        abs(sample_profile[key] - target_profile[key]) / scale for key, scale in scales
    ]
    return sum(parts) / len(parts)


def extract_sample(source):
    """Return the writing-sample section of a fixture, if present."""
    if "## 我的写作样本" not in source or "## 待改文字" not in source:
        return ""
    sample = source.split("## 我的写作样本", 1)[1].split("## 待改文字", 1)[0]
    return sample.strip()


def analyze(original, rewrite, sample=None):
    """Return all deterministic proxy metrics for one pair."""
    original_stripped = score.strip_non_prose(original)
    rewrite_stripped = score.strip_non_prose(rewrite)
    han_in = score.han_count(original_stripped)
    han_out = score.han_count(rewrite_stripped)
    result = {
        "han_original": han_in,
        "han_rewrite": han_out,
        "han_ratio": (han_out / han_in) if han_in else 0.0,
        "tokens": token_report(original, rewrite),
        "similarity": similarity_report(original, rewrite),
        "profile_original": style_profile(original),
        "profile_rewrite": style_profile(rewrite),
    }
    if sample:
        sample_profile = style_profile(sample)
        result["profile_sample"] = sample_profile
        result["style_distance_sample_original"] = style_distance(
            sample_profile, result["profile_original"]
        )
        result["style_distance_sample_rewrite"] = style_distance(
            sample_profile, result["profile_rewrite"]
        )
        result["rewrite_closer_to_sample"] = (
            result["style_distance_sample_rewrite"]
            <= result["style_distance_sample_original"]
        )
    return result


def load_pair(input_path, reply_path, scenario=None):
    """Read fixture input and reply files; return (source, original, rewrite, note)."""
    source = input_path.read_text(encoding="utf-8")
    reply = reply_path.read_text(encoding="utf-8")
    config = score.SCENARIOS.get(scenario or "", {})
    body_in = score.scenario_input(source, config)
    body_out, note = score.split_reply_note(reply)
    return source, body_in, body_out, note


def print_report(result):
    print("=== 改写质量代理指标 ===")
    print(
        f"汉字数: 原文 {result['han_original']} / 改稿 {result['han_rewrite']}"
        f"（比值 {result['han_ratio']:.3f}）"
    )
    tokens = result["tokens"]
    print("\n=== 事实保真（数字、拉丁词、书名、限定词）===")
    print(f"数字: 原文 {tokens['numbers_original']}")
    print(f"数字: 改稿 {tokens['numbers_rewrite']}")
    print(f"缺失数字: {tokens['missing_numbers']}")
    print(f"新增数字: {tokens['added_numbers']}")
    print(f"缺失拉丁词/缩写: {tokens['missing_latin']}")
    print(f"新增拉丁词/缩写: {tokens['added_latin']}")
    print(f"缺失书名: {tokens['missing_titles']}")
    print(f"新增书名: {tokens['added_titles']}")
    print(f"改稿未保留的限定词: {tokens['missing_limit_markers']}")
    numeric_ok = not (
        tokens["missing_numbers"]
        or tokens["added_numbers"]
        or tokens["missing_titles"]
        or tokens["added_titles"]
    )
    print(f"数字/书名检查: {'未发现缺失或新增' if numeric_ok else '需要人工核对'}")

    sim = result["similarity"]
    print("\n=== 形态相似度 ===")
    print(f"全文相似度: {sim['full_similarity']:.3f}")
    print(f"去标点内容相似度: {sim['content_similarity']:.3f}")
    print(f"去标点后内容一致（只改标点）: {'是' if sim['content_identical'] else '否'}")

    prof = result["profile_rewrite"]
    orig = result["profile_original"]
    print("\n=== 风格画像 ===")
    print(
        f"原文: 破折号 {orig['dash_per_1000']:.2f}/千字, 感叹号 "
        f"{orig['exclaim_per_1000']:.2f}/千字, 第一人称 {orig['first_person_per_1000']:.2f}/千字, "
        f"句长均值 {orig['sentence_mean']:.1f}, CV {orig['sentence_cv']:.2f}"
    )
    print(
        f"改稿: 破折号 {prof['dash_per_1000']:.2f}/千字, 感叹号 "
        f"{prof['exclaim_per_1000']:.2f}/千字, 第一人称 {prof['first_person_per_1000']:.2f}/千字, "
        f"句长均值 {prof['sentence_mean']:.1f}, CV {prof['sentence_cv']:.2f}"
    )
    if "style_distance_sample_original" in result:
        print("\n=== 风格距离（越小越接近样本）===")
        print(f"样本→原文: {result['style_distance_sample_original']:.3f}")
        print(f"样本→改稿: {result['style_distance_sample_rewrite']:.3f}")
        print(
            "改稿比原文更接近样本: "
            + ("是" if result["rewrite_closer_to_sample"] else "否")
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=sorted(score.SCENARIOS))
    parser.add_argument("--input", required=True, help="fixture or original file")
    parser.add_argument("--reply", required=True, help="agent reply file")
    parser.add_argument("--sample", help="optional writing-sample file")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    args = parser.parse_args()

    input_path = Path(args.input)
    reply_path = Path(args.reply)
    if not input_path.is_file():
        print(f"missing input: {input_path}", file=sys.stderr)
        return 2
    if not reply_path.is_file():
        print(f"missing reply: {reply_path}", file=sys.stderr)
        return 2

    source, original, rewrite, _note = load_pair(input_path, reply_path, args.scenario)
    sample = ""
    if args.sample:
        sample = Path(args.sample).read_text(encoding="utf-8")
    elif args.scenario in ("04-sample-priority", "13-style-preserve"):
        sample = extract_sample(source)
    result = analyze(original, rewrite, sample or None)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
