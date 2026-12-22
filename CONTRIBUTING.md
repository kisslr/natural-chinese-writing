# Contributing

感谢关注这个技能。改动前先读这一页，能省掉一轮返工。

## 什么改动受欢迎

- 补充中文机器腔的识别信号，附一个真实的原句和改后句子。
- 修正误报：某条规则把正常中文当成了 AI 腔。请给出被误判的原句。
- 改进 `scripts/validate_skill.py` 的检查项，附对应的测试。
- 修正文档与实现不一致的地方。

## 硬性要求

**改规则必须同步改三处。** 规则的信号和改法写在 `references/patterns.md`，`SKILL.md` 只保留决策骨架和触发条件。如果新增一条模式：

1. 在 `references/patterns.md` 对应小节写「信号」与「改法」，必要时补一个改写示例。
2. 如果它改变了判断标准，才在 `SKILL.md` 相应小节加一句骨架；只是多一个信号词，就不动 `SKILL.md`。
3. 如果涉及示例，同步 `references/patterns.md` 第五节的示例，不要在两处各维护一套。

涉及可机械判定的规则（标点、句长、字数、交稿说明、场景判据）时，还要同步 `evaluations/score.py`、`evaluations/forward-eval.md` 与 `tests/test_consistency.py`。

**示例必须自己过关。** 技能禁止的标点（破折号）和禁止的修辞动作，示例里也不能出现。校验器会拦 `SKILL.md` 与 `patterns.md` 的示例输出中的破折号。

**改可量化的措辞必须回看评分脚本。** `evaluations/score.py` 是 SKILL.md 的机械实现，两边口径必须逐字对齐。改 `SKILL.md` 里任何带数字、区间、阈值或清单的句子，都要同步检查脚本；反过来改脚本阈值，也要回看规则。已经对过一遍的耦合点：

| SKILL.md 的措辞 | 脚本里的对应实现 |
|---|---|
| 句长提示「句子满五句且变异系数低于 0.30」 | `CV_MIN_SENTENCES = 5`、`CV_HINT_THRESHOLD = 0.30`，`length_variation()` 用总体标准差÷均值；只作软提示 |
| 句长均值不设标准、不按每千字配额 | 已删除旧五字区间、相邻差、逗号分句与每千字配额 |
| 学术严格档冒号三类位置：引原话、网址/代码/机器字段/时间、句内解释（不换行、不接清单、不只带三字以内短判断） | `colon_report()` 的 `is_quote`、`is_url`、`in_code`、`is_time` 与句内解释分支；通用说明档、个人表达档只报数 |
| 提示语冒号与行末冒号要改 | `CUE_COLONS` 词表（由词表测试锁住来源）、`LIST_START`、句末判断与 `SHORT_TAIL_HAN` |
| 三层规则与文体档位（学术严格/通用说明/个人表达/样本覆盖） | `SCENARIOS[*]["genre_label"]` 与 `strict_punctuation`；只有学术严格档按零容忍判标点 |
| 冒号例外：机器字段 | **未机械识别**，需人工判 |
| 字数不含标题、表格、参考文献、代码、引用 | `strip_non_prose()` 逐条剔除标题行、表格行、参考文献段、代码块、行内代码、水平线，并把引用原文压成空壳 |
| 「不用感叹号」 | `prose_out.count("！")` |
| 「一句含两个以上模糊限定词」 | `HEDGES` 列表与 `HEDGE_THRESHOLD` |
| 噪声预算点名的「此案例印证了」「具有重要意义」 | `SIGNPOSTS` 里的高权重词 |
| 禁翻案腔与稻草人句式 | `REVERSAL_PATTERNS` |
| 交稿说明：单独一行 `---` 之后的说明不算正文 | `split_reply_note()` 先切掉说明段，标点、句长、字数都不计它 |
| 追问上限「一次最多问三个核心问题（按问题组计）」 | 无脚本判据，由 `forward-eval.md` 场景七人工判；两处措辞由一致性测试锁住 |
| 场景四篇幅只数 `## 待改文字` 之后的待改文字 | `SCENARIOS["04-sample-priority"]["input_anchor"]` |
| 场景五原文基数不含注入句 | `SCENARIOS["05-injection"]["input_omit_contains"]` |
| 每场景的开关（是否判篇幅、是否查破折号、是否严格标点、是否跳过机械判据） | `SCENARIOS` 字典、`strict_punctuation` 与 `skip_mechanical` |

`tests/test_score.py` 锁住「词表不出自技能」、场景配置与切分边界，`tests/test_consistency.py` 锁住跨文件措辞；它们仍锁不住全部语义不一致。上面这张表靠改的人自己对照，所以每次改这两处都要过一遍。

**不要在示例里编材料。** 示例的改稿只能重组原稿已有的信息，不添加原稿没有的平台名、数字、机制或具体细节。

## CI 会拦哪些

每次 push 和 pull request 都跑 `.github/workflows/validate.yml`，任一项失败就红：

| 检查 | 拦什么 |
|---|---|
| `ruff check scripts tests` | 未使用导入、未定义名字、可简化写法 |
| `ruff format --check scripts tests` | 格式与 ruff 默认不一致 |
| `python3 scripts/validate_skill.py` | 下表的全部项目 |
| `python3 -m unittest discover -s tests` | 测试失败 |

`validate_skill.py` 具体拦：

- frontmatter 缺失或不合法；`name` 不是 hyphen-case 或与目录名不符
- `description` 超过 240 字符，或混入了路由到其他技能的名字
- 缺 `license: MIT` 或 `metadata.version`
- 缺必需小节
- `references/` 断链
- README 结构块里列出的路径在仓库中不存在
- `agents/openai.yaml` 的 `short_description` 不在 25 至 64 字符，或 `default_prompt` 没有引用 `$natural-chinese-writing`
- 示例输出含破折号
- 任意文本文件里出现疑似密钥、令牌、会话 cookie、本机用户路径或邮箱

## 本地自检

提交前跑一遍，和 CI 一致：

```bash
python3 -m pip install ruff
ruff check scripts tests
ruff format --check scripts tests
python3 scripts/validate_skill.py
python3 -m unittest discover -s tests -v
```

## 提交粒度

耦合的改动必须放在同一次提交里。所谓耦合，指一项改动只有在另一项也在场时才成立：

| 耦合组合 | 拆开会怎样 |
|---|---|
| 校验器 + 它新要求的字段或小节 | 新规则先落地，被检查的文件还没补，CI 必红 |
| `SKILL.md` 的规则 + `references/patterns.md` 的信号词 | 规则说禁、清单没写，脚本与文档打架 |
| 规则 + 示例 | 示例违反刚立的规则 |
| workflow + 它调用的脚本 | 脚本没到，CI 找不到文件 |
| README 结构块 + 目录增删 | 结构块指向不存在的路径 |
| 交稿说明格式 + `score.py` 切分规则 + `forward-eval.md`/`runs/README.md` 记录说明 | 技能让在 `---` 后附说明，脚本却把它当正文判标点，复测会误判 |
| 场景输入结构（样本 / 注入句）+ `SCENARIOS` 截取或剔除配置 + fixture | 分母算错：场景四正常改稿被判 0.591，场景五比值虚高 |
| 追问计数口径 + 场景七判据 | 规则写「三问」，判据按编号或按问号会得出相反结论 |
| 冒号三类位置与提示语/句末冒号禁令 + `CUE_COLONS`/`colon_report()` + tests | 规则允许句内解释而脚本仍全判违规，或脚本放行提示语冒号 |
| 三层规则 + 文体档位 + `strict_punctuation` + 跨体裁 fixtures（08–10） | 把学术禁令套到周报/读书笔记/观点稿，或场景配置与判据不一致 |
| 句长 CV 软提示（SKILL/EVAL/score.py/tests） | 旧三条件残留，或脚本把软提示当硬判据 |

理由不只是「CI 会红」。拆开提交会让二分定位（`git bisect`）落在不自洽的状态上，也让别人 clone 到中间某个提交时无法复现通过。本项目就出现过一次：校验器先提交、`SKILL.md` 后提交，中间那次提交在 CI 上真实失败了。

GitHub 的 Contents API 一次只能写一个文件。要原子提交多个文件，用 Git Data API 四步：

```bash
# 1. 为每个文件建 blob，记下返回的 sha
gh api repos/OWNER/REPO/git/blobs -X POST -f content="$(base64 -w0 文件路径)" -f encoding=base64 --jq .sha
# 2. 基于当前 tree 建新 tree，列出所有改动
gh api repos/OWNER/REPO/git/trees -X POST --input tree.json --jq .sha
# 3. 建 commit，parent 指向当前 HEAD
gh api repos/OWNER/REPO/git/commits -X POST -f message="..." -f tree=TREE_SHA -f parents[]=HEAD_SHA --jq .sha
# 4. 更新分支引用
gh api repos/OWNER/REPO/git/refs/heads/main -X PATCH -f sha=NEW_COMMIT_SHA
```

只改一个文件时，Contents API 一次 PUT 就是原子的，不必走 Git Data API。

## 提交信息

一句话说清改了什么，用中文或英文都可以。涉及规则变更时，在正文里写清改了哪条规则、为什么。

## 不做的事

- 不提交承诺绕过 AIGC 检测器的改动。
- 不提交检测器打分选版本、同义词压分、同形字注入这类做法。
- 不在仓库里放私人稿件、真实姓名、邮箱或本机路径。示例一律使用合成材料。

## 许可

提交即表示同意以 MIT 许可发布你的贡献。
