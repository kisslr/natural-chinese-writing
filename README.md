# natural-chinese-writing

一个面向中文课程作业、论文、报告和读书笔记的 Agent Skill。把读起来像机器写的文字改得像真人写的，同时守住事实、证据、信息量和必要限定。

它解决的不是「能不能通过某个检测器」，而是「这段话像一个具体的人在讲事情吗」。

## 它做什么

- **先定文体再取规则**：学术写作、职业文本、观点稿各自读取对应规则，不把学术禁令套到别的文体上。
- **守住内容与篇幅**：事实、数字、引文、出处、因果关系一律不改；润色后篇幅原则上不低于原文九成二。
- **两遍改稿**：第一遍管词句和标点，第二遍看篇章骨架；结构审计看提纲而不是盯正文。
- **保留个人声音**：用户给出写作样本时，先提炼六维风格假设，让样本偏好覆盖默认偏好。
- **长文一致性**：会话内维护术语与论点表，防止后文与前文的用词和结论打架。
- **交稿前数字扫描**：把破折号、冒号、路标、翻案句的数量写下来，零也要写零；句长写成数字序列判断节奏。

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
- **改稿**：直接给出改好的全文，只在改动较大时用一行说明改了哪几类问题。

## 结构

```text
skills/natural-chinese-writing/
├── SKILL.md                  决策骨架、两条底线、两遍流程、交稿扫描
├── agents/
│   └── openai.yaml           接口元数据、显示名与默认提示
└── references/
    └── patterns.md           模式清单、改写示例（按需读取，不预加载）
scripts/
└── validate_skill.py         结构校验，标准库，无依赖
```

## 明确不做的事

- 不承诺绕过任何 AIGC 检测器。
- 不做检测器打分选版本、按检测分数换同义词、同形字或错别字注入、正式文本里刻意加口吃。
- 不处理排版、参考文献格式、LaTeX 命令和交叉引用，只改纯中文叙述句。

## 许可

MIT。见 [LICENSE](LICENSE)。
