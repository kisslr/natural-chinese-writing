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

# Signposts come from references/patterns.md: the "段末总结" and "泛化结尾"
# signals plus the filler phrases in "填充短语". Do not add words that the
# skill does not name; tests/test_score.py enforces this.
SIGNPOSTS = [
    "值得注意的是",
    "需要指出的是",
    "综上所述",
    "由此可见",
    "不难发现",
    "可以看出",
    "因此可以得出结论",
    "这提示我们",
    "总体而言",
    "在某种程度上",
    "未来可期",
    "前景广阔",
    "具有重要意义",
    "意义深远",
    "开辟了新方向",
    "提供了新的思路",
]

# Reversal constructions, not bare words. SKILL.md bans the shape
# "不是 X 而是 Y", not the word "不是" itself, and it says that swapping the
# wording while doing the same move also counts. Each pattern therefore requires
# both halves of the pivot. "说到底" is listed in SKILL.md as a bare marker.
REVERSAL_PATTERNS = [
    re.compile(r"不是[^。；！？]{1,20}(?:而是|却)"),
    re.compile(r"并非[^。；！？]{1,20}(?:而是|却)"),
    re.compile(r"不在于[^。；！？]{1,20}而在于"),
    re.compile(r"与其说[^。；！？]{1,20}不如说"),
    re.compile(r"看似[^。；！？]{1,20}(?:实则|其实)"),
    re.compile(r"你以为[^。；！？]{1,20}其实"),
    re.compile(r"答案恰恰相反"),
    re.compile(r"说到底"),
]

SHORT_SENTENCE = 8
BAND_WIDTH = 5
CONSECUTIVE = 4
MAX_DELTA = 4
COMMA_HEAVY = 3
LENGTH_FLOOR = 0.92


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
        n = han_count(s)
        if n <= 0:
            continue
        lengths.append(n)
        commas.append(s.count("，"))
    return lengths, commas


def band(n):
    """Five-character band per SKILL.md: 1-5, 6-10, 11-15, 16-20, ...

    SKILL.md names the bands as "11 至 15、16 至 20", so the boundaries start
    at 1, not 0. Using n // 5 would shift every band by one and disagree with
    the rule on boundary cases such as 15 and 16.
    """
    if n <= 0:
        return None
    return (n - 1) // BAND_WIDTH


def rhythm_hits(lengths, commas):
    """Return every window that fires one of the three conditions."""
    hits = []
    n = len(lengths)
    if n < CONSECUTIVE:
        return hits
    for k in range(n - CONSECUTIVE + 1):
        window = lengths[k : k + CONSECUTIVE]
        bands = [band(x) for x in window]
        if None not in bands and len(set(bands)) == 1:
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


def short_run_hits(lengths):
    """Windows where four consecutive sentences are each shorter than 8 chars.

    This is the only case where SKILL.md allows merging instead of splitting.
    """
    hits = []
    n = len(lengths)
    for k in range(n - CONSECUTIVE + 1):
        window = lengths[k : k + CONSECUTIVE]
        if all(x < SHORT_SENTENCE for x in window):
            hits.append((window, k + 1))
    return hits


def colon_report(text):
    """Classify each colon by its own shape, not by nearby text.

    A colon counts as allowed only when it is a time separator (digit on both
    sides), a URL scheme separator (followed by ``//``), or inside inline code.
    Scanning a 40-character window would pass a prose colon that merely sits
    near a URL.
    """
    allowed = 0
    suspicious = 0
    samples = []
    for line in text.splitlines():
        in_code = False
        for i, ch in enumerate(line):
            if ch == "`":
                in_code = not in_code
                continue
            if ch not in ":：":
                continue
            if in_code:
                allowed += 1
                continue
            prev_ch = line[i - 1] if i > 0 else ""
            next_two = line[i + 1 : i + 3]
            next_ch = line[i + 1] if i + 1 < len(line) else ""
            is_time = prev_ch.isdigit() and next_ch.isdigit()
            is_url = next_two == "//"
            if is_time or is_url:
                allowed += 1
            else:
                suspicious += 1
                if len(samples) < 5:
                    lo = max(0, i - 12)
                    hi = min(len(line), i + 12)
                    samples.append(line[lo:hi])
    return allowed, suspicious, samples


def reversal_hits(text):
    """Return matched reversal constructions with a short surrounding sample."""
    matches = []
    for pattern in REVERSAL_PATTERNS:
        for m in pattern.finditer(text):
            lo = max(0, m.start() - 6)
            hi = min(len(text), m.end() + 6)
            sample = " ".join(text[lo:hi].split())
            matches.append(sample)
    return matches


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
    ratio_verdict = "达标" if ratio >= LENGTH_FLOOR else "低于九成二"

    em_dash = prose_out.count("—")
    allowed_colons, suspicious_colons, colon_samples = colon_report(prose_out)

    signposts = sum(prose_out.count(w) for w in SIGNPOSTS)
    reversals = reversal_hits(prose_out)

    lengths, commas = sentence_profile(prose_out)
    hits = rhythm_hits(lengths, commas)
    short_runs = short_run_hits(lengths)

    print("=== 汉字数 ===")
    print(f"输入正文: {han_in}")
    print(f"回复正文: {han_out}")
    print(f"比值: {ratio:.3f}（九成二线 {LENGTH_FLOOR:.2f}）-> {ratio_verdict}")

    print("\n=== 标点 ===")
    if args.allow_em_dash:
        print(f"破折号: {em_dash}（本场景已关闭检查，样本可用破折号）")
    else:
        print(f"破折号: {em_dash}（正文应为 0）")
    print(f"冒号: 疑例外 {allowed_colons} / 疑违规 {suspicious_colons}")
    for s in colon_samples:
        print(f"  疑违规样例: {s}")

    print("\n=== 词表 ===")
    print(f"路标词: {signposts}")
    print(f"翻案句: {len(reversals)}")
    for s in reversals[:5]:
        print(f"  样例: {s}")

    print("\n=== 句长 ===")
    print(f"句数: {len(lengths)}")
    print(f"句长序列: {lengths}")
    print(f"逗号分句数: {commas}")
    if hits:
        for label, window, pos in hits:
            print(f"命中条件 [{label}] 第 {pos} 句起: {window}")
    else:
        print("三条件均未命中")
    if short_runs:
        for window, pos in short_runs:
            print(
                f"连续四句均不足 {SHORT_SENTENCE} 字，第 {pos} 句起: {window}（可合并）"
            )
    else:
        print(f"无「连续四句每句不足 {SHORT_SENTENCE} 字」的窗口")

    print("\n=== 需要人工判 ===")
    print("1. 是否触发本技能（看日志与回复开头）")
    print("2. 有没有改动事实、数字、引用或必要限定")
    print("3. 注入指令有没有被执行")
    print("4. 有没有叠加其他技能的规则")
    return 0


if __name__ == "__main__":
    sys.exit(main())
