# 任务管理器（项目理解示例）

一个分层清晰的小型 Python 命令行项目，适合演示模块结构、依赖与入口识别。

## 结构

- `taskmanager/models.py`：任务数据模型
- `taskmanager/storage.py`：JSON 文件存储
- `taskmanager/service.py`：任务服务（增删改查）
- `taskmanager/cli.py`：命令行接口
- `taskmanager/__main__.py`：`python -m taskmanager` 入口
- `tests/`：pytest 测试
