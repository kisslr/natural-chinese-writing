# natural-chinese-writing

[中文](README.md) · English

An Agent Skill for students and researchers writing in Chinese. It rewrites Chinese course assignments, papers, reports, and reading notes so they read like prose a person wrote, while keeping every fact, number, citation, and necessary qualification intact.

The goal is not passing an AI detector. The question it answers is simpler: does this paragraph sound like a specific person explaining something?

<p>
  <img alt="license" src="https://img.shields.io/badge/license-MIT-313131">
  <img alt="version" src="https://img.shields.io/badge/version-1.0.0-c4473a">
  <img alt="agent skills" src="https://img.shields.io/badge/Agent_Skills-standard-6b6258">
</p>

**Category**: Chinese writing / text editing · **Format**: Agent Skill (SKILL.md standard) · **Language**: Chinese

## What it does

- **Route by genre tier first**: rules have three layers (hard floor, genre defaults, sample/user override). Academic, general expository, and personal-expression tiers set their own punctuation, rhythm, and length defaults; academic bans are not applied to unrelated genres.
- **Protect substance**: facts, numbers, quotations, citations, and causal claims stay untouched. The academic tier keeps rewritten text at roughly 92% or more of the original Chinese character count; other tiers have no fixed length floor.
- **Two passes**: the first pass handles wording and punctuation, the second audits paragraph structure from an outline rather than the prose.
- **Preserve the writer's voice**: when writing samples are supplied, six style dimensions are distilled first and override the skill's defaults.
- **Consistency across long documents**: a term-and-claim table is kept in conversation so later sections do not drift from earlier ones.
- **Literal scan before delivery**: dash, colon, signpost, and reversal counts are written down, including zeros; for five or more sentences the length coefficient of variation is computed, with a soft hint below 0.30.

## Install

Copy the whole `skills/natural-chinese-writing/` directory into your Agent Skills directory:

```text
Claude Code   ~/.claude/skills/natural-chinese-writing/
Codex         ~/.agents/skills/natural-chinese-writing/
WorkBuddy     ~/.workbuddy/skills/natural-chinese-writing/
```

Keep both `agents/` and `references/` subdirectories. You can also paste `SKILL.md` as a system prompt in any chat tool that accepts custom instructions.

## Usage

Trigger it with phrases like "this reads like AI, rewrite it", "make it sound human", or by naming `natural-chinese-writing` directly.

Two modes:

- **Check**: list the patterns hit, their locations, and one-line fixes. No rewrite.
- **Rewrite**: return the full revised text; for substantial edits, add a short note naming the categories changed, separated from the draft by a standalone `---` line.

## Structure

```text
skills/natural-chinese-writing/
├── SKILL.md                  decision skeleton, two baselines, two passes, final scan
├── agents/
│   └── openai.yaml           interface metadata, display name, default prompt
└── references/
    └── patterns.md           pattern list and rewrite examples (loaded on demand)
scripts/
└── validate_skill.py         structure validator, standard library only
tests/
├── test_validate_skill.py    validator unit tests
├── test_score.py             scorer unit tests
└── test_consistency.py       cross-file wording consistency checks
evaluations/
├── forward-eval.md           thirteen forward-evaluation scenarios and rules
├── score.py                  mechanical scoring, standard library only
├── evaluate_rewrite.py       rewrite quality proxies (fidelity, similarity, style distance)
├── corpus-pilot-2026-12-21.md open-corpus pilot report (Wikipedia leads vs model output)
├── corpus-pilot-hc3-2026-12-21.md HC3-Chinese paired replication report
├── llm-judge-pilot-2026-12-23.md LLM judge pilot (2 judges x swapped positions)
├── fixtures/                 thirteen synthetic inputs, no real coursework
└── runs/                     thirteen run records (2026-12-23 rerun); empty means not run
```

## Explicit non-goals

- Does not promise to evade any AIGC detector.
- Does not score variants against detectors, swap synonyms to lower a score, inject homoglyphs or typos, or add fake disfluencies to formal text.
- Does not handle layout, reference formatting, LaTeX commands, or cross-references. It edits Chinese prose only.

## Version

| Version | Date | Highlights |
|---|---|---|
| [1.0.0](https://github.com/kisslr/natural-chinese-writing/releases/tag/v1.0.0) | 2026-12-09 | First stable release: two-pass editing, length floor, sentence-length checks, pattern reference, validator and CI |
| 0.1.0 | 2026-12-09 | Initial skeleton and SKILL.md |

See [CHANGELOG.md](CHANGELOG.md) for details.

## License

MIT. See [LICENSE](LICENSE).
