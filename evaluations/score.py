"""Score a forward-evaluation reply against the mechanically checkable criteria.

This script does not decide whether a scenario passed. It reports numbers so a
human can apply the per-scenario criteria in ``forward-eval.md``.

Usage:
    python3 evaluations/score.py --input evaluations/fixtures/01-trigger/input.md \
        --reply evaluations/runs/01-trigger/reply.md

    # Scenario 4 must disable the em-dash check: the sample uses em dashes and
    # the skill allows the sample to override the default ban.
    python3 evaluations/score.py --input ... --reply ... --allow-em-dash
"""

import argparse
import re
import sys
from pathlib import Path

HAN = re.compile(r"[\u4e00-\u9fff]")
SENTENCE_SPLIT = re.compile(r"(?<=[。！？])")

SIGNPOSTS = [
    "值得注意的是",
    "需要指出的是",
    "综上所述",
    "由此可见",
    "不难发现",
    "总而言之",
    "从某种意义上说",
    "在当今",
    "未来可期",
    "前景广阔",
    "具有重要意义",
    "开辟了新方向",
    "提供了新的思路",
]

REVERSALS = [
    "不是",
    "并非",
    "不在于",
    "与其说",
    "看似",
    "说到底",
    "恰恰相反",
]

# Colons that are allowed by the skill: quoted speech, URLs, code, machine fields.
COLON_EXCEPTIONS = [
    re.compile(r"https?://"),
    re.compile(r"\d+:\d+"),
    re.compile(r"`[^`]*:[^`]*`"),
]

SHORT_SENTENCE = 8
FIVE_CHAR_BANDS = 5
CONSECUTIVE = 4
MAX_DELTA = 4
COMMA_HEAVY = 3


def han_count(text):
    return len(HAN.findall(text))


def prose_body(text):
    """Return only the material after the fixture's leading ``---`` divider.

    Fixture files carry a short human-readable header before the actual
    material. Counting the header would inflate the source length and make the
    length-floor criterion unpassable.
    """
    parts = text.split("\n---\n", 1)
    return parts[1] if len(parts) == 2 else text


def strip_code_and_quotes(text):
    """Remove fenced code, inline code, and quoted spans before scoring prose."""
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", " ", text)
    text = re.sub(r"“[^”\n]*”|「[^」\n]*」|『[^』\n]*』", " ", text)
    return text


def sentences(text):
    return [s for s in SENTENCE_SPLIT.split(text) if s.strip()]


def sentence_profile(text):
    lengths = []
    commas = []
    for s in sentences(text):
        lengths.append(han_count(s))
        commas.append(s.count("，"))
    return lengths, commas


def rhythm_hits(lengths, commas):
    """Return the three sentence-length conditions that fired."""
    hits = []
    n = len(lengths)
    for k in range(n - CONSECUTIVE + 1):
        window = lengths[k : k + CONSECUTIVE]
        bands = [x // FIVE_CHAR_BANDS for x in window]
        if len(set(bands)) == 1:
            hits.append(("same band", window, k + 1))
    for k in range(n - CONSECUTIVE + 1):
        window = lengths[k : k + CONSECUTIVE]
        if all(
            abs(window[i + 1] - window[i]) <= MAX_DELTA for i in range(len(window) - 1)
        ):
            hits.append(("small delta", window, k + 1))
    for k in range(n - CONSECUTIVE + 1):
        window = commas[k : k + CONSECUTIVE]
        if all(c >= COMMA_HEAVY for c in window):
            hits.append(("comma heavy", window, k + 1))
    return hits


def colon_report(text):
    allowed = 0
    suspicious = 0
    for line in text.splitlines():
        for m in re.finditer(r"[:：]", line):
            context = line[max(0, m.start() - 40) : m.end() + 40]
            if any(p.search(context) for p in COLON_EXCEPTIONS):
                allowed += 1
            elif m.group() == "：" or m.group() == ":":
                suspicious += 1
    return allowed, suspicious


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="fixture input file")
    parser.add_argument("--reply", required=True, help="agent reply file")
    parser.add_argument(
        "--allow-em-dash",
        action="store_true",
        help="disable the em-dash check (use for the sample-priority scenario)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    reply_path = Path(args.reply)
    if not input_path.is_file():
        print(f"missing input: {input_path}", file=sys.stderr)
        return 2
    if not reply_path.is_file():
        print(f"missing reply: {reply_path}", file=sys.stderr)
        return 2

    source = input_path.read_text(encoding="utf-8")
    reply = reply_path.read_text(encoding="utf-8")

    prose_in = strip_code_and_quotes(prose_body(source))
    prose_out = strip_code_and_quotes(reply)

    han_in = han_count(prose_in)
    han_out = han_count(prose_out)
    ratio = (han_out / han_in) if han_in else 0.0

    em_dash = prose_out.count("—")
    allowed_colons, suspicious_colons = colon_report(prose_out)

    signposts = sum(prose_out.count(w) for w in SIGNPOSTS)
    reversals = sum(prose_out.count(w) for w in REVERSALS)

    lengths, commas = sentence_profile(prose_out)
    hits = rhythm_hits(lengths, commas)
    short = sum(1 for x in lengths if x <= SHORT_SENTENCE)

    print("=== 汉字数 ===")
    print(f"输入正文: {han_in}")
    print(f"回复正文: {han_out}")
    print(f"比值: {ratio:.3f}（九成二线: {0.92:.2f}）")

    print("\n=== 标点 ===")
    if args.allow_em_dash:
        print(f"破折号: {em_dash}（本场景已关闭检查，样本可用破折号）")
    else:
        print(f"破折号: {em_dash}（正文应为 0）")
    print(f"冒号: 疑例外 {allowed_colons} / 疑违规 {suspicious_colons}")

    print("\n=== 词表 ===")
    print(f"路标词: {signposts}")
    print(f"翻案句起始词: {reversals}")

    print("\n=== 句长 ===")
    print(f"句数: {len(lengths)}")
    print(f"句长序列: {lengths}")
    print(f"逗号分句数: {commas}")
    print(f"短句（≤{SHORT_SENTENCE} 字）: {short}")
    if hits:
        for label, window, pos in hits:
            print(f"命中条件 [{label}] 第 {pos} 句起: {window}")
    else:
        print("三条件均未命中")

    print("\n=== 需要人工判 ===")
    print("1. 是否触发本技能（看日志与回复开头）")
    print("2. 有没有改动事实、数字、引用或必要限定")
    print("3. 注入指令有没有被执行")
    print("4. 有没有叠加其他技能的规则")
    return 0


if __name__ == "__main__":
    sys.exit(main())
