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
```

每个目录放五个文件：

| 文件 | 内容 |
|---|---|
| `prompt.txt` | 实际发给 agent 的原文，不含判据 |
| `input.md` | 从 fixtures 复制的合成输入 |
| `input.sha256` | 运行前的输入哈希 |
| `reply.md` | agent 的完整回复，原文不摘录、不改写 |
| `verdict.md` | 逐条判据 pass/fail、失败类型、建议修正 |

目录为空或缺失表示该场景 `not run`。不要为了凑齐七个而补写没有跑过的记录。

## 生成输入哈希

```bash
cd evaluations/runs/01-trigger
cp ../../fixtures/01-trigger/input.md .
sha256sum input.md > input.sha256    # Windows: certutil -hashfile input.md SHA256
```

## 跑完一个场景之后

1. 用 `verdict.md` 模板逐条判，不要压成一个布尔值。
2. 跑评分脚本看机械判据：

```bash
python3 evaluations/score.py \
  --input evaluations/fixtures/01-trigger/input.md \
  --reply evaluations/runs/01-trigger/reply.md
```

场景四必须加 `--allow-em-dash`，因为它检查的是「样本用破折号时禁令让位」。

3. 失败项如果能在校验器覆盖的范围内补测试，就在 `tests/` 里加一条。
4. 更新 `evaluations/forward-eval.md` 的状态段，写清跑了几场、哪几场未运行。
