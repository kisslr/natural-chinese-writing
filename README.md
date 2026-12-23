# natural-chinese-writing

一个面向中文课程作业、论文、报告和读书笔记的 Agent Skill。把读起来像机器写的文字改得像真人写的，同时守住事实、证据、信息量和必要限定。

English: [README_EN.md](README_EN.md)

它解决的不是「能不能通过某个检测器」，而是「这段话像一个具体的人在讲事情吗」。

<p>
  <img alt="license" src="https://img.shields.io/badge/license-MIT-313131">
  <img alt="version" src="https://img.shields.io/badge/version-1.0.0-c4473a">
  <img alt="agent skills" src="https://img.shields.io/badge/Agent_Skills-standard-6b6258">
</p>

**类别**：中文写作 / 文本编辑 · **形态**：Agent Skill（SKILL.md 标准）· **语言**：中文

此仓库属于「写作辅助」类 Agent Skill。同类项目侧重去除 AI 检测痕迹，本技能侧重在不改动事实的前提下让中文表达自然、有判断、有节奏，并自带结构校验器与 CI。

## 它做什么

- **先定文体档位再取规则**：规则分硬底线、文体默认、样本与用户覆盖三层；学术严格档、通用说明档、个人表达档各自取标点、句长与篇幅规则，不把学术禁令套到别的文体上。
- **守住内容**：事实、数字、引文、出处、因果关系一律不改；学术严格档默认保量不低于原文九成二，其他档位不设字数下限。
- **两遍改稿**：第一遍管词句和标点，第二遍看篇章骨架；结构审计看提纲而不是盯正文。
- **保留个人声音**：用户给出写作样本时，先提炼六维风格假设，让样本偏好覆盖默认偏好。
- **长文一致性**：会话内维护术语与论点表，防止后文与前文的用词和结论打架。
- **交稿前数字扫描**：把破折号、冒号、路标、翻案句的数量写下来，零也要写零；句子满五句时算句长变异系数，低于 0.30 给节奏提示。

## 安装

把 `skills/natural-chinese-writing/` 整个目录放进你的 Agent Skills 目录：

```text
Claude Code   ~/.claude/skills/natural-chinese-writing/
Codex         ~/.agents/skills/natural-chinese-writing/
WorkBuddy     ~/.workbuddy/skills/natural-chinese-writing/
```

完整安装需保留 `agents/` 与 `references/` 两个子目录。也可以把 `SKILL.md` 当作系统提示词贴进任何支持自定义指令的对话。

## 使用

触发方式：说「这段太 AI 了改一下」「像人写的」「去 AI 味」「读着别扭」，或直接点名 `natural-chinese-writing`。

两种模式：

- **检查**：只列命中的模式、原句位置和改法，不改稿。
- **改稿**：直接给出改好的全文，只在改动较大时用单独一行 `---` 隔开一两句说明，写明改了哪几类问题。

## 结构

```text
skills/natural-chinese-writing/
├── SKILL.md                  决策骨架、两条底线、两遍流程、交稿扫描
├── agents/
│   └── openai.yaml           接口元数据、显示名与默认提示
└── references/
    └── patterns.md           模式清单、改写示例（按需读取，不预加载）
scripts/
└── validate_skill.py         结构校验与敏感内容扫描，标准库，无依赖
tests/
├── test_validate_skill.py    校验器的单元测试
├── test_score.py             评分脚本的单元测试
└── test_consistency.py       跨文件口径一致性断言
evaluations/
├── forward-eval.md           十三个前向评估场景、判据与运行规程
├── score.py                  机械判据评分脚本（标准库）
├── evaluate_rewrite.py       改写质量代理指标（保真、相似度、风格距离）
├── corpus-pilot-2026-12-21.md 开放语料试点报告（维基百科导言 vs 模型生成）
├── corpus-pilot-hc3-2026-12-21.md HC3-Chinese 大规模配对复测报告
├── llm-judge-pilot-2026-12-23.md LLM 自动评审试点（2 评审 × 正反位置）
├── fixtures/                 十三套合成输入，不含真实材料
└── runs/                     十三场运行记录（2026-12-23 复测），空表示未运行
```

## 项目文件

| 文件 | 作用 |
|---|---|
| `SKILL.md` | 技能入口，决策骨架与硬规则 |
| `references/patterns.md` | 信号词与改法清单，按需读取 |
| `scripts/validate_skill.py` | 结构、元数据、示例标点与敏感内容校验 |
| `tests/` | 校验器与评分脚本的单元测试 |
| `evaluations/` | 前向评估协议、十三套合成输入、评分脚本、改写质量代理指标、十三场运行记录（2026-12-23 复测 13/13 通过）、两份开放语料报告与自动评审试点 |
| `CONTRIBUTING.md` | 改规则的三处同步要求与 CI 拦截清单 |
| `SECURITY.md` | 安全边界与报告方式 |

## 明确不做的事

- 不承诺绕过任何 AIGC 检测器。
- 不做检测器打分选版本、按检测分数换同义词、同形字或错别字注入、正式文本里刻意加口吃。
- 不处理排版、参考文献格式、LaTeX 命令和交叉引用，只改纯中文叙述句。

## 版本

| 版本 | 日期 | 主要变化 |
|---|---|---|
| [1.0.0](https://github.com/kisslr/natural-chinese-writing/releases/tag/v1.0.0) | 2026-12-09 | 首个稳定版：两遍改稿、保量原则、句长三条件、模式清单、校验器与 CI |
| 0.1.0 | 2026-12-09 | 初始骨架与 SKILL.md |

完整记录见 [CHANGELOG.md](CHANGELOG.md)。

## 许可

MIT。见 [LICENSE](LICENSE)。
