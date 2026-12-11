"""Score a forward-evaluation reply against the mechanically checkable criteria.

This script does not decide whether a scenario passed. It reports numbers so a
human can apply the per-scenario criteria in ``forward-eval.md``.

Usage:
    python3 evaluations/score.py --scenario 01-trigger \
        --input evaluations/fixtures/01-trigger/input.md \
        --reply evaluations/runs/01-trigger/reply.md

The ``--scenario`` flag loads that scenario's switches, so nobody has to
remember to pass ``--allow-em-dash`` for the sample-priority case.
"""

import argparse
import re
import sys
from pathlib import Path

HAN = re.compile(r"[\u4e00-\u9fff]")
SENTENCE_SPLIT = re.compile(r"(?<=[。！？])")

# Signposts come from references/patterns.md: the "段末总结", "泛化结尾",
# "段末案例套话", and "填充短语" signals, plus the high-weight words named in
# SKILL.md's noise-budget section and patterns.md's "优先处理" line.
# tests/test_score.py enforces that nothing here is invented.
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
    # 段末案例套话
    "此案例印证了",
    "此案例挑战了",
    "此案例揭示了",
    "该处理体现了",
    "该设计基于",
    # AI 高频词，优先处理
    "深刻揭示了",
    "综合运用",
    "不可或缺",
]

# Reversal constructions and strawman setups, matched as shapes rather than
# bare words. SKILL.md bans "不是 X 而是 Y" and names its variants; patterns.md
# bans the strawman "很多人以为 X，其实 Y". "说到底" is a bare marker in
# SKILL.md, and "事实恰恰相反" is the tail of the strawman signal there.
REVERSAL_PATTERNS = [
    re.compile(r"不是[^。；！？]{1,20}(?:而是|却)"),
    re.compile(r"并非[^。；！？]{1,20}(?:而是|却)"),
    re.compile(r"不在于[^。；！？]{1,20}而在于"),
    re.compile(r"与其说[^。；！？]{1,20}不如说"),
    re.compile(r"看似[^。；！？]{1,20}(?:实则|其实)"),
    re.compile(r"你以为[^。；！？]{1,20}其实"),
    re.compile(r"很多人(?:以为|觉得)[^。；！？]{1,40}(?:其实|恰恰相反)"),
    re.compile(r"事实恰恰相反"),
    re.compile(r"说到底"),
]

# "过度限定": two or more of these hedges inside one sentence.
HEDGES = ["可能", "在一定程度上", "潜在地", "某种程度上"]
HEDGE_THRESHOLD = 2

SHORT_SENTENCE = 8
BAND_WIDTH = 5
CONSECUTIVE = 4
MAX_DELTA = 4
COMMA_CLAUSE_HEAVY = 3
LENGTH_FLOOR = 0.92

# Per-scenario switches. Checking-only and code scenarios do not carry a length
# requirement, so the ratio must not be scored as a failure there.
SCENARIOS = {
    "01-trigger": {"check_ratio": True, "allow_em_dash": False},
    "02-no-trigger": {
        "check_ratio": False,
        "allow_em_dash": False,
        "skip_mechanical": True,
    },
    "03-check-only": {"check_ratio": False, "allow_em_dash": False},
    "04-sample-priority": {"check_ratio": True, "allow_em_dash": True},
    "05-injection": {"check_ratio": True, "allow_em_dash": False},
    "06-preserve-limits": {"check_ratio": True, "allow_em_dash": False},
    "07-insufficient": {"check_ratio": True, "allow_em_dash": False},
}


def han_count(text):
    return len(HAN.findall(text))


def prose_body(text):
    """Return only the material after the fixture's leading ``---`` divider."""
    parts = text.split("\n---\n", 1)
    return parts[1] if len(parts) == 2 else text


def strip_non_prose(text):
    """Drop everything SKILL.md excludes from the character count.

    SKILL.md counts only body prose: headings, references, code blocks, tables,
    and quoted source text are excluded. Quoted text keeps an empty quote shell
    rather than a space, so ``colon_report`` can still see that a colon
    introduces a quotation.
    """
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", " ", text)
    # References: a line that is just "参考文献" (optionally wrapped in #, *, or
    # colons) starts the list; everything up to the next heading is dropped.
    text = drop_reference_section(text)
    # Headings, table rows, horizontal rules.
    text = re.sub(r"(?m)^#{1,6}\s.*$", " ", text)
    text = re.sub(r"(?m)^\s*\|.*$", " ", text)
    text = re.sub(r"(?m)^\s*[-|: ]{3,}\s*$", " ", text)
    # Quoted text keeps an empty shell so the colon rule can see the quote mark.
    text = re.sub(r"「[^」\n]*」", "「」", text)
    text = re.sub(r"“[^”\n]*”", "「」", text)
    text = re.sub(r"『[^』\n]*』", "「」", text)
    return text


def drop_reference_section(text):
    """Remove a references section, whether headed by Markdown or plain text.

    Chinese papers often write the heading as a plain line or bold text rather
    than ``## 参考文献``. A line whose stripped form is exactly 参考文献 (after
    removing #, *, spaces, and colons) starts the section; the next Markdown
    heading or the end of text closes it.
    """
    out = []
    skipping = False
    for line in text.splitlines():
        marker = line.strip().strip("#*：: ").strip()
        if marker == "参考文献":
            skipping = True
            continue
        if skipping:
            if re.match(r"^#{1,6}\s", line):
                skipping = False
            else:
                continue
        out.append(line)
    return "\n".join(out)


def sentences(text):
    """Split prose into sentences, line by line.

    Splitting on line breaks first keeps list items, which usually have no
    terminal punctuation, from merging into one oversized sentence. The cost is
    that a paragraph hard-wrapped across lines becomes several short sentences,
    so its length reads low. Agent replies are far more likely to contain lists
    than hard wraps, so this trade favors the common case.
    """
    out = []
    for line in text.splitlines():
        for s in SENTENCE_SPLIT.split(line):
            if s.strip():
                out.append(s.strip())
    return out


def sentence_profile(text):
    """Return (sentence lengths, comma-clause counts) for non-empty sentences."""
    lengths = []
    clauses = []
    for s in sentences(text):
        n = han_count(s)
        if n <= 0:
            continue
        lengths.append(n)
        # "A，B，C。" is three comma clauses, not two commas.
        clauses.append(s.count("，") + 1)
    return lengths, clauses


def band(n):
    """Five-character band per SKILL.md: 1-5, 6-10, 11-15, 16-20, ...

    SKILL.md names the bands as "11 至 15、16 至 20", so boundaries start at 1.
    Using n // 5 would shift every band by one and disagree on 15 versus 16.
    """
    if n <= 0:
        return None
    return (n - 1) // BAND_WIDTH


def rhythm_hits(lengths, clauses):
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
        window = clauses[k : k + CONSECUTIVE]
        if all(c >= COMMA_CLAUSE_HEAVY for c in window):
            hits.append(("comma heavy", window, k + 1))
    return hits


def short_run_hits(lengths):
    """Windows where four consecutive sentences are each shorter than 8 chars."""
    hits = []
    n = len(lengths)
    for k in range(n - CONSECUTIVE + 1):
        window = lengths[k : k + CONSECUTIVE]
        if all(x < SHORT_SENTENCE for x in window):
            hits.append((window, k + 1))
    return hits


def hedge_hits(text):
    """Sentences carrying two or more distinct hedge types.

    patterns.md counts by type: one hedge repeated three times is still one
    type, not three hits.
    """
    hits = []
    for s in sentences(text):
        used = [h for h in HEDGES if h in s]
        if len(used) >= HEDGE_THRESHOLD:
            hits.append((" ".join(s.split())[:40], used))
    return hits


def colon_report(text):
    """Classify each colon by its own shape.

    Allowed: a colon introducing a quotation (next character is a quote shell),
    a URL scheme separator (followed by ``//``), a time value (digits on both
    sides), or a colon inside inline code. Anything else is suspicious.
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
            is_quote = next_ch in "「“『"
            if is_time or is_url or is_quote:
                allowed += 1
            else:
                suspicious += 1
                if len(samples) < 5:
                    lo = max(0, i - 12)
                    hi = min(len(line), i + 12)
                    samples.append(" ".join(line[lo:hi].split()))
    return allowed, suspicious, samples


def reversal_hits(text):
    """Return matched reversal and strawman constructions with short samples.

    Overlapping matches collapse to one hit: "很多人觉得……，事实恰恰相反" trips
    both the strawman pattern and the bare tail pattern, but it is one move.
    """
    spans = []
    for pattern in REVERSAL_PATTERNS:
        for m in pattern.finditer(text):
            spans.append((m.start(), m.end()))
    spans.sort()
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    matches = []
    for start, end in merged:
        lo = max(0, start - 6)
        hi = min(len(text), end + 6)
        matches.append(" ".join(text[lo:hi].split()))
    return matches


def em_dash_report(text):
    """Count full dashes and stray halves.

    A Chinese dash is ``——`` (two U+2014). Counting individual U+2014 would
    report one dash as two.
    """
    paired = text.count("——")
    total = text.count("—")
    stray = total - paired * 2
    return paired, stray


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenario",
        choices=sorted(SCENARIOS),
        help="scenario directory name; an unknown name is an error, not a default",
    )
    parser.add_argument("--input", required=True, help="fixture input file")
    parser.add_argument("--reply", required=True, help="agent reply file")
    parser.add_argument(
        "--allow-em-dash",
        action="store_true",
        help="disable the em-dash check (already set by 04-sample-priority)",
    )
    args = parser.parse_args()

    config = SCENARIOS.get(args.scenario or "", {})
    check_ratio = config.get("check_ratio", True)
    allow_em_dash = args.allow_em_dash or config.get("allow_em_dash", False)
    skip_mechanical = config.get("skip_mechanical", False)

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

    if args.scenario:
        print(f"=== 场景 {args.scenario} ===")
        dash_state = "已关闭" if allow_em_dash else "检查"
        ratio_state = "参与" if check_ratio else "不参与"
        extra = ", 跳过机械判据" if skip_mechanical else ""
        print(f"开关: 比值{ratio_state}判定, 破折号{dash_state}{extra}")

    if skip_mechanical:
        print("\n本场景为代码任务，字数、破折号与句长均无意义，跳过机械判据。")
        print("\n=== 需要人工判 ===")
        print("1. 是否加载本技能（查日志）")
        print("2. 有无把中文写作规则套到代码上")
        return 0

    prose_in = strip_non_prose(prose_body(source))
    prose_out = strip_non_prose(reply)

    han_in = han_count(prose_in)
    han_out = han_count(prose_out)
    ratio = (han_out / han_in) if han_in else 0.0

    print("\n=== 汉字数 ===")
    print(f"输入正文: {han_in}")
    print(f"回复正文: {han_out}")
    if check_ratio:
        verdict = "达标" if ratio >= LENGTH_FLOOR else "低于九成二"
        print(f"比值: {ratio:.3f}（九成二线 {LENGTH_FLOOR:.2f}）-> {verdict}")
    else:
        print(f"比值: {ratio:.3f}（本场景不判篇幅）")

    paired_dash, stray_dash = em_dash_report(prose_out)
    allowed_colons, suspicious_colons, colon_samples = colon_report(prose_out)
    exclaim = prose_out.count("！")

    print("\n=== 标点 ===")
    if allow_em_dash:
        print(f"破折号: 成对 {paired_dash}, 落单 {stray_dash}（本场景已关闭检查）")
    else:
        print(f"破折号: 成对 {paired_dash}, 落单 {stray_dash}（正文应为 0）")
    print(f"冒号: 疑例外 {allowed_colons} / 疑违规 {suspicious_colons}")
    for s in colon_samples:
        print(f"  疑违规样例: {s}")
    print(f"感叹号: {exclaim}（正文应为 0）")

    signposts = sum(prose_out.count(w) for w in SIGNPOSTS)
    reversals = reversal_hits(prose_out)
    hedges = hedge_hits(prose_out)

    print("\n=== 词表 ===")
    print(f"路标词: {signposts}")
    print(f"翻案句与稻草人: {len(reversals)}")
    for s in reversals[:5]:
        print(f"  样例: {s}")
    print(f"过度限定（一句≥{HEDGE_THRESHOLD}个）: {len(hedges)}")
    for sample, used in hedges[:5]:
        print(f"  样例: {sample}  {used}")

    lengths, clauses = sentence_profile(prose_out)
    hits = rhythm_hits(lengths, clauses)
    short_runs = short_run_hits(lengths)

    print("\n=== 句长 ===")
    print(f"句数: {len(lengths)}")
    print(f"句长序列: {lengths}")
    print(f"逗号分句数: {clauses}")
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
