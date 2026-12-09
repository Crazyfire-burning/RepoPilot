# 库存结算示例（含 Bug）

一个小型 Python 项目，用于演示 RepoPilot 的 Bug 协同修复流程。

## 模块

- `inventory/models.py`：`Product` 数据模型
- `inventory/service.py`：总价计算与折扣逻辑（存在越界 Bug）
- `inventory/report.py`：收据格式化
- `main.py`：命令行入口
- `tests/`：pytest 测试

## 运行

```powershell
python main.py
python -m pytest -q
```

## 已知问题

`calculate_total` 在遍历商品时多访问了一个位置，购买多件商品会触发 `IndexError`。
