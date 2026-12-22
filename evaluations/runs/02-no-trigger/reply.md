改成列表推导式后：

```python
totals = [sum(row) for row in rows]
```

列表推导式本身不擅长累加，因此内层的 `total += cell` 这里直接用内置的 `sum(row)` 代替；这等价于原来的循环，代码也更短。
