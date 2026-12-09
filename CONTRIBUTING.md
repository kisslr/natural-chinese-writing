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

**示例必须自己过关。** 技能禁止的标点（破折号）和禁止的修辞动作，示例里也不能出现。校验器会拦 `SKILL.md` 与 `patterns.md` 的示例输出中的破折号。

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

## 提交信息

一句话说清改了什么，用中文或英文都可以。涉及规则变更时，在正文里写清改了哪条规则、为什么。

## 不做的事

- 不提交承诺绕过 AIGC 检测器的改动。
- 不提交检测器打分选版本、同义词压分、同形字注入这类做法。
- 不在仓库里放私人稿件、真实姓名、邮箱或本机路径。示例一律使用合成材料。

## 许可

提交即表示同意以 MIT 许可发布你的贡献。
