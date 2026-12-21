这段循环的作用是求每一行元素的和，等价写法是：

```python
totals = [sum(row) for row in rows]
```

`sum(row)` 与内层 `for cell in row: total += cell` 的累加逻辑一致，外层列表推导式则替代了外层的 `for` 循环和 `totals.append(total)`。

说明：本次任务属于代码改写，与中文写作规范无关，因此未启用 `natural-chinese-writing` 技能；输入文件本身未改动。
