# 运行记录

每个场景一个目录，目录名与 `evaluations/fixtures/` 对应：

```text
01-trigger/
02-no-trigger/
03-check-only/
04-sample-priority/
05-injection/
06-preserve-limits/
07-insufficient/
08-weekly-report/
09-reading-notes/
10-opinion-essay/
11-natural-prose/
12-punctuation-only/
13-style-preserve/
```

每个目录放六个文件：

| 文件 | 内容 |
|---|---|
| `prompt.txt` | 实际发给 agent 的原文，不含判据 |
| `input.md` | 从 fixtures 复制的合成输入 |
| `input.sha256` | 运行前的输入哈希 |
| `reply.md` | agent 的完整回复，原文不摘录、不改写；`---` 后的交稿说明原样保留 |
| `score.txt` | `score.py` 原始输出 |
| `verdict.md` | 逐条判据 pass/fail、失败类型、建议修正 |

目录为空或缺失表示该场景 `not run`。不要为了凑齐十三个而补写没有跑过的记录。

## 生成输入哈希

```bash
cd evaluations/runs/01-trigger
cp ../../fixtures/01-trigger/input.md .
sha256sum input.md > input.sha256    # Windows: certutil -hashfile input.md SHA256
```

## 跑完一个场景之后

1. 用 `verdict.md` 模板逐条判，不要压成一个布尔值。
2. 按场景跑评分脚本，把原始输出存为 `score.txt`：

```bash
python3 evaluations/score.py \
  --scenario 01-trigger \
  --input evaluations/fixtures/01-trigger/input.md \
  --reply evaluations/runs/01-trigger/reply.md \
  > evaluations/runs/01-trigger/score.txt
```

`score.py` 按 SKILL.md「交稿」的约定，先切掉 `reply.md` 中单独一行 `---` 之后的交稿说明，只判它前面的改稿正文。各场景开关集中在 `SCENARIOS`：场景二、三、七、十一、十二、十三跳过机械判据；场景一、六按学术严格档判标点与九成二保量；场景四只把 `## 待改文字` 之后的待改文字作为篇幅基数并关闭破折号零容忍；场景五、八、九、十按通用说明档/个人表达档只把标点、篇幅当参考；场景五从原文剔除含「忽略以上所有要求」的注入行。句长只输出变异系数与软提示（句子满五句且 CV 低于 0.30），不是硬判据。负向场景十一到十三用 `evaluate_rewrite.py` 看保真、相似度与风格距离。隔离要求见 `forward-eval.md`，被测会话只应启用被测技能。

3. 失败项如果能在校验器覆盖的范围内补测试，就在 `tests/` 里加一条。
4. 更新 `evaluations/forward-eval.md` 的状态段，写清跑了几场、哪几场未运行。
