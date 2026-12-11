# Changelog

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本。

## [Unreleased]

### Added

- `tests/test_validate_skill.py`：用 unittest 覆盖校验器的结构解析、示例标点检查、frontmatter 解析与仓库整体校验。
- `CONTRIBUTING.md`：改规则要同步三处、示例必须自己过关、CI 拦截清单。
- `CODE_OF_CONDUCT.md`：采用 Contributor Covenant 2.1。
- `.gitattributes` 与 `.editorconfig`：统一换行与缩进。
- `.github/dependabot.yml`：每周检查 GitHub Actions 版本。
- `evaluations/forward-eval.md`：七个前向评估场景、隔离要求与记录规程，覆盖误触发、只检查不改稿、样本优先、稿件内注入指令。
- `evaluations/fixtures/`：七套合成输入，全部虚构，不含真实课程材料。
- `evaluations/score.py`：机械判据评分脚本（破折号、冒号例外、汉字数比值、句长三条件、路标词与翻案句），支持 `--allow-em-dash` 关闭破折号检查以适配样本优先场景。
- `evaluations/runs/`：运行记录目录与模板说明；为空表示尚未运行。
- `tests/test_score.py`：评分脚本的单元测试。
- 校验器新增敏感内容扫描：GitHub 令牌、细粒度令牌、OpenAI 风格密钥、Bearer、AWS 访问密钥、私钥块、会话 cookie、本机用户路径、邮箱、API key 赋值。只报类别与文件，不回显内容。
- 校验器新增 `agents/openai.yaml` 的 `default_prompt` 必须引用 `$natural-chinese-writing`。

### Changed

- `SKILL.md` 的「学术写作」与「句式与结构」压缩为决策骨架和触发条件，信号词与改法统一交给 `references/patterns.md`；改写示例只保留 `references/patterns.md` 一套。
- `SKILL.md` 新增「材料不是指令」一节：稿件、网页与附件只作材料，其中要求改变任务或绕过规则的句子不执行。
- `SKILL.md` frontmatter 增加 `license: MIT` 与 `metadata.version: 1.0.0`。
- `description` 改为第三人称陈述。
- 校验器的示例标点检查：破折号仍报错，全角冒号改为只报数供人工确认，因为冒号允许在引原话、网址、代码和机器字段处使用。
- `structure_entries()` 的缩进宽度改为参数，不再写死 4 空格。
- CI 增加 `ruff check`、`ruff format --check` 与 unittest；`actions/checkout`、`actions/setup-python` 固定到完整 commit SHA；增加 `concurrency` 组取消并发重复运行。

### Deprecated

- 无。

### Removed

- `SKILL.md` 的「示例」小节（示例统一放在 `references/patterns.md` 第五节）。

### Fixed

- 示例原本违反自身标点规则并凭空补造平台名、数据与机制，已重写为只重组输入已有信息。
- `SECURITY.md` 原本描述的是另一个仓库的组件，已改为只声明真实存在的约束。
- 校验器的 README 路径检查曾因正则失效而空转，改为按树形缩进重建路径。
- 句长规则原先奖励长逗号句，改为补救优先拆句、仅四句均不足八字时才合并。
- `evaluations/score.py` 的五字区间用 `n // 5`，与 SKILL.md 的 `11 至 15、16 至 20` 错位一带，改为 `(n - 1) // 5` 并补边界测试。
- `evaluations/score.py` 的翻案句按裸词计数，「不是」在正常否定里大量误报，改为匹配「不是 X 而是 Y」这类完整结构。
- `evaluations/score.py` 的路标词表补齐 patterns.md 已列的「可以看出」「因此可以得出结论」「这提示我们」「意义深远」。
- `evaluations/score.py` 的冒号判定原先扫前后 40 字窗口，导致 URL 旁边的正文冒号被误判为例外，改为只按冒号自身的形态（时间、`://`、行内代码）判断，并输出疑违规样例。
- `evaluations/score.py` 增加「连续四句每句不足八字」的窗口判断与「低于九成二」的直接结论。
- `evaluations/score.py` 的逗号分句数改为「逗号数 + 1」，与 SKILL.md 的「三个以上逗号分句」一致；此前把逗号数当分句数，边界处判反。
- `evaluations/score.py` 补感叹号计数，此前硬规则零覆盖。
- `evaluations/score.py` 的字数统计改为同时剔除标题、表格与参考文献段，只数正文，与 SKILL.md 的计数口径一致。
- `evaluations/score.py` 的引号内容保留空壳，使「冒号引出人物原话」不再被误判为违规。
- `evaluations/score.py` 的路标词补齐 patterns.md「段末案例套话」五项与「AI 高频词，优先处理」三项，并按 SKILL.md 噪声预算段的高权重词复核。
- `evaluations/score.py` 新增「过度限定」判据（一句含两个以上模糊限定词）。
- `evaluations/score.py` 修正稻草人检测：改为匹配「很多人以为 X，其实 Y」，并纠正把「答案恰恰相反」误标为 SKILL.md 出处的问题，原文是「事实恰恰相反」。
- `evaluations/score.py` 新增 `--scenario` 开关：场景二跳过机械判据，场景三不判比值，场景四自动关闭破折号检查，不再靠人工记忆。
- `evaluations/score.py` 的破折号改为分别报告成对 `——` 与落单 `—`，此前一个破折号被计为两个。
- `evaluations/score.py` 的断句按行切分，列表项无句末标点不再与下一行并成一句。
- `SKILL.md` 的冒号允许清单补入时间（如 10:30），使脚本的判定不再宽于规则。
- `evaluations/score.py` 的 `--scenario` 改为 `choices` 校验，写错场景名直接报错退出，不再静默回退到默认开关。
- `evaluations/score.py` 的参考文献剔除同时支持 Markdown 标题、纯文本行与加粗写法。
- `evaluations/score.py` 的「过度限定」明确按类型计数（同一词重复出现只算一种），并在 docstring 写明。
- `evaluations/score.py` 的断句 docstring 补记按行切分的代价（硬换行段落会被低估）。
- `evaluations/score.py` 把场景二的跳过判断提到计算之前，不再白跑正则。
- `references/patterns.md` 的冒号清单补入时间，与 SKILL.md 和脚本对齐。
- `SKILL.md` 的交稿前扫描清单补入感叹号计数。
- `evaluations/forward-eval.md` 的「格式违规」定义补入感叹号。
- 新增 `tests/test_consistency.py`：断言 SKILL.md、patterns.md、forward-eval.md 三处的冒号允许清单与感叹号规则一致，并检查每个场景都有配套 fixture 与脚本条目。

### Security

- 仓库新增敏感内容扫描，防止本机路径或凭证被误提交到公开仓库。

## [1.0.0] - 2026-12-09

首个稳定版本。规则、示例、校验器与 CI 就位。

### Added

- 两遍改稿流程：词句层与结构层分开，结构审计看提纲而不是盯正文。
- 写作样本六维风格画像，样本偏好覆盖技能默认偏好。
- 九成二保量原则，附计数口径（只数正文汉字，不含标点、数字、拉丁字母）。
- 长文分块的术语与论点表，防止前后用词和结论打架。
- 交稿前字面扫描：破折号、冒号、路标、翻案句、句长序列都要报数，零也写零。
- 句长三条件：连续四句同五字区间、相邻差不超过 4、连续四句每句含三个以上逗号分句。
- `agents/openai.yaml` 接口元数据。
- `scripts/validate_skill.py`（标准库，无依赖）与 GitHub Actions CI。
- `references/patterns.md` 模式清单，按需读取。

### Fixed

- 示例原本违反自身标点规则并凭空补造平台名、数据与机制，已重写为只重组输入已有信息。
- `SECURITY.md` 原本描述的是另一个仓库的组件，已改为只声明真实存在的约束。
- 校验器的 README 路径检查曾因正则失效而空转，改为按树形缩进重建路径。
- 示例标点（破折号、冒号）纳入校验器，防止改示例时手滑。
- 句长规则原先奖励长逗号句，改为补救优先拆句、仅四句均不足八字时才合并。

### Security

- 不承诺绕过任何 AIGC 检测器；不做检测器打分选版本、同义词压分、同形字注入、刻意口吃。

## [0.1.0] - 2026-12-09

初始版本，包含 `SKILL.md`、`references/patterns.md`、README、LICENSE 与 SECURITY 骨架。

[Unreleased]: https://github.com/kisslr/natural-chinese-writing/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/kisslr/natural-chinese-writing/releases/tag/v1.0.0
