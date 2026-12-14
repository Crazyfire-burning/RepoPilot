# RepoPilot

> 以**可交互代码关系模型**为核心的本地仓库探索工作台。
> 先看架构、函数调用与数据流；LLM 只负责解释，双 Agent 修复是辅助闭环。

RepoPilot 面向需要快速接触陌生代码仓库的开发者。导入项目后，用户不需要先写 Prompt，而是直接进入「项目探索」：

- **架构视图**：项目 → 目录 → 文件，以及仓库内部可解析的 import 依赖。
- **调用视图**：Python 函数/方法的静态调用关系、调用点、调用者与被调用者。
- **数据流视图**：函数参数、显式返回值、简单赋值/读取/返回关系。

每个节点和关系都带相对路径、行号、源码证据与解析状态。无法保守解析的调用不会被画成确定边。

---

## 1. 产品定位

| 是 | 不是 |
|---|---|
| 可探索、可追溯的代码关系模型 | 只生成一份项目总结的聊天工具 |
| 确定性索引 + Python AST 分析 | 所有语言完整的调用图/数据流 |
| LLM 基于真实节点和源码做解释 | 让 LLM 创建节点、边或行号 |
| RepairAgent + TestAgent 的辅助修复闭环 | 自动改代码、自动安装依赖 |

项目理解**不经过 Agent Workflow**：`GraphService` 直接读取索引并构建图谱；没有 LLM 时仍然完整可用。

---

## 2. 界面

| 总览 | 项目探索 |
|---|---|
| ![总览](docs/screenshots/home.png) | ![项目探索](docs/screenshots/explorer.png) |

**修复审批（辅助闭环）**：TestAgent 预审查 + hash 校验 + 人工审批；批准后才应用 Patch。

<img src="docs/screenshots/approval.png" width="860" alt="修复审批">

**报告与历史**：运行事件、证据、Patch、审查、审批与验证结果可下载。

![报告与历史](docs/screenshots/reports.png)

---

## 3. 快速开始

推荐 Python 3.11–3.13，Streamlit 1.49+。

```powershell
cd D:\AAA\人工智能应用与开发\RepoPilot

python -m venv --system-site-packages .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

默认地址 `http://localhost:8501`。

`.env` 中可配置任意 OpenAI 兼容接口：

```ini
REPOPILOT_LLM_PROVIDER=auto
REPOPILOT_LLM_API_KEY=sk-...
REPOPILOT_LLM_BASE_URL=https://api.deepseek.com/v1
REPOPILOT_LLM_MODEL=deepseek-chat
```

不配置 Key 时进入离线确定性模式：图谱、节点详情和搜索仍可用；AI 解释会明确显示模板摘要。

---

## 4. 演示路径

### A. 探索项目结构（约 1 分钟）

架构视图按 `contains` 父子关系递归布局：项目根节点在左，目录逐级展开，文件作为叶子节点挂在所属目录下；文件名显示在节点旁，悬浮显示完整路径。`imports` 是独立依赖图层，默认关闭，可通过「显示文件依赖」开关查看，不参与树状坐标计算。

1. 打开「项目管理」→「内置演示项目」→ 导入 `python_inventory_bug`。
2. 进入「项目探索」→「架构视图」。
3. 点击 `inventory`、`service.py`，查看右侧路径、行号与源码。
4. 搜索 `calculate_total`，聚焦节点。

### B. 查看调用关系（约 1 分钟）

调用视图以 `ExecutionFlow` 为单位：入口来自 `if __name__ == "__main__"` 中实际调用的函数、`__main__.py` 或 `[project.scripts]`；没有可靠入口时不会回退到第一个函数。另提供「指定函数局部关系」模式，并明确标注它不是完整执行流程。

1. 切到「调用视图」，聚焦 `main`。
2. 观察 `main → format_receipt → summarize` 的局部调用。
3. 点击任意节点查看调用者/被调用者；边列表显示调用表达式与行号。
4. 无法解析的 `print`、`round` 等不会画成确定边。

### C. 查看数据流（约 1 分钟）

1. 切到「数据流视图」，选择 `calculate_total`。
2. 查看 `items` 参数、`total` 定义与 `return` 事实。
3. 数据流是静态代码线索，不代表运行时真实值；分支/循环来源标记为 partial。

### D. 辅助 Bug 修复（约 1–2 分钟）

1. 打开「AI 工作台」，选择「Bug 修复」，输入：
   > 库存结算出现 IndexError：calculate_total 计算总价值时多遍历了一次，请定位原因并修复。
2. RepairAgent 生成 Patch；TestAgent 先审查，页面显示“语义审查 / 仅规则审查”。
3. 进入「修复审批」：查看目标文件、hash、测试计划与 Diff。
4. 批准后 Patch 只应用到 `working/`；TestAgent 执行真实 pytest。
5. 「报告与历史」查看审查、审批、验证和最终报告。

---

## 5. 架构

```text
Streamlit pages
  ├── 项目总览 / 项目管理
  ├── 项目探索（架构 / 调用 / 数据流）  ← 主入口
  └── AI 工作台 / 修复审批 / 报告       ← 辅助

Services
  ├── GraphService       架构图 / 调用图 / 数据流图 / 节点详情
  ├── GraphExplainService LLM 解释（可选）
  ├── ProjectService / ReportService / ApprovalService
  └── RuntimeDiagnosticService 环境、依赖、配置、入口检查

Indexing
  ├── Tree-sitter 多语言索引
  ├── PythonCallAnalyzer    AST 调用点与保守目标解析
  └── PythonDataflowAnalyzer 参数、返回值、基础 def-use

Repair Workflow（辅助）
  classify → load manifest → CodeAgent/RepairAgent
           → TestAgent.review_patch
                ├─ approved → 人工审批 → apply_patch
                │                     → TestAgent.validate_patch
                ├─ needs_revision → RepairAgent（有限次）
                └─ rejected → final_report
```

关键原则：

- `source/` 只读，`working/` 才允许被已批准 Patch 修改。
- 调用图只展示可保守解析的 Python 调用；不按同名函数跨文件盲目连边。
- Patch 应用前校验 Patch hash 与目标文件 hash；新 Patch 必须重新审查和审批。
- 测试只执行登记命令，`argv` 数组、超时、输出截断、环境白名单。

---

## 6. 目录结构

```text
RepoPilot/
├── app.py                         # 总览：探索为主动作
├── pages/
│   ├── 1_Projects.py              # 项目导入与管理
│   ├── 2_Workbench.py             # AI 辅助诊断 / 修复
│   ├── 3_Approval.py              # 审查结果 + 审批 + 回滚
│   ├── 4_Reports.py               # 报告与历史
│   └── 5_Project_Explorer.py      # 项目探索主入口
├── src/repo_pilot/
│   ├── indexing/
│   │   ├── python_call_analyzer.py
│   │   └── python_dataflow_analyzer.py
│   ├── services/
│   │   ├── graph_service.py
│   │   ├── graph_explain_service.py
│   │   └── runtime_diagnostic.py
│   ├── visualization/plotly_graph.py
│   ├── schemas/graph.py
│   ├── schemas/dataflow.py
│   ├── schemas/review.py
│   ├── graph/                      # 审查 + 审批 + 修复工作流
│   ├── agents/                     # RepairAgent / TestAgent
│   ├── language/                   # Tree-sitter 适配器
│   ├── tools/                      # 只读 / Patch / 测试工具
│   └── ui_helpers.py
├── tests/
├── demo_projects/
├── docs/screenshots/
├── .env.example
├── requirements.txt
└── pyproject.toml
```

---

## 7. 图谱数据与证据

- 节点：`project / directory / file / function / method / parameter / variable / return`
- 关系：`contains / imports / calls / passes_argument / returns / defines / uses / depends_on / returns_local`
- 所有 ID 由稳定字段生成；节点/边尽量携带 `file_path`、`line`、`expression`、`resolution` 和 `confidence`。
- 解析状态：`resolved / partial / ambiguous / unresolved`。
- 单文件解析失败写入诊断，不阻断其他文件索引。
- 图谱缓存按 `project_id + index_version + view + focus` 失效；重建索引后不会复用旧图。

---

## 8. 安全设计

| 风险 | 措施 |
|---|---|
| 路径穿越/绝对路径 | `normalize_rel_path` + `safe_join` + 真实路径边界检查 |
| 未审批修改 | 审批状态机 + `apply_approved_patch` 唯一入口 + hash 校验 |
| 旧 Patch 覆盖新修改 | 应用前重新校验目标文件 hash；不一致拒绝并标记 stale |
| 任意命令执行 | 只执行登记命令；可执行文件白名单；`argv` 数组；无 shell |
| 单文件解析失败 | 捕获异常写入 diagnostics，继续索引其他文件 |
| LLM 编造事实 | 提示词约束 + 只提供真实节点/源码；事实字段不由 LLM 覆盖 |
| 审查被跳过 | TestAgent 预审查节点；规则审查显式标注“非语义” |

---

## 9. 运行数据

```text
workspace/projects/{project_id}/
├── project.json
├── source/                 # 原始只读基线
├── working/                # 工作副本
├── index/                  # files / symbols / imports / relations / diagnostics / manifest
└── runs/{run_id}/
    ├── task.json
    ├── events.jsonl
    ├── issues.json
    ├── evidence.json
    ├── repair_plan.json
    ├── patch.diff
    ├── review_result.json   # TestAgent 预审查
    ├── approval.json
    ├── application.json
    ├── validation_report.json
    └── final_report.md / final_report.json
```

---

## 10. 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

当前测试：**56 collected / 54 passed / 2 skipped**（Windows 符号链接权限导致 2 个跳过）。

覆盖：

- Workspace 导入、忽略规则、上限、路径穿越、符号链接、重置/删除；
- 多语言索引、import 解析、入口识别、单文件解析失败诊断；
- 架构图、Python 调用图、基础数据流、节点详情与搜索；
- GraphService 缓存失效与项目隔离；
- RuntimeDiagnosticService 环境/依赖/日志检查；
- TestAgent 预审查 + 审批 + 应用 + 测试 + 有限返工；
- MCP 工具发现/调用/越权路径拒绝；
- Streamlit 页面（`streamlit.testing.v1.AppTest`，含项目探索页）。

---

## 11. 命令行

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m repo_pilot.cli projects
.\.venv\Scripts\python.exe -m repo_pilot.cli import D:\path\to\repo --name demo
.\.venv\Scripts\python.exe -m repo_pilot.cli summary <project_id>
.\.venv\Scripts\python.exe -m repo_pilot.cli understand <project_id> 解释这个项目的模块结构
.\.venv\Scripts\python.exe -m repo_pilot.cli bug <project_id> 结算时报 IndexError，请修复 calculate_total
.\.venv\Scripts\python.exe -m repo_pilot.cli resume <project_id> <run_id> approve
```

---

## 12. 已知边界

- 架构图只画仓库内部可解析 import；第三方依赖在文件详情中展示。
- 架构图布局只使用 `contains` 父子关系；`imports` 默认隐藏且不参与坐标计算。
- 调用视图展示静态可达关系，不代表运行时轨迹；分支、循环和动态派发可能影响实际执行路径。
- 调用图目前只对 Python 做保守解析；Java/JavaScript/C/C++ 暂以架构图为主。
- 数据流只覆盖函数边界参数/返回值和简单 def-use；不承诺 CFG/PDG/SSA、分支合并和对象字段追踪。
- 不自动安装依赖、不执行未知启动脚本、不自动启动服务。
- 修复是辅助功能，只处理有限范围的 Bug；超出审查/返工轮次后安全结束。

---

## 13. 代码量

产品代码不做进一步压缩；V6 优先保证功能完整、可读性和测试质量。测试、演示项目和文档保持可读格式。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
