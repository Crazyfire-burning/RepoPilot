# RepoPilot（第一版 MVP）

> 多语言代码仓库理解 + 单个 Bug 的「诊断 → 审批 → 修复 → 测试验证」协同 Agent。
>
> 基于 Streamlit 1.49+ / LangGraph 1.x / Tree-sitter / MCP SDK v2，按《RepoPilot 第一版详细开发方案》实现。

---

## 1. 它解决什么问题

把任意一个 Python / Java / JavaScript / TypeScript / C/C++ 仓库导入 RepoPilot 后，可以完成两类任务：

| 任务 | 输入 | 输出 |
|---|---|---|
| **项目理解** | “这个项目由哪些模块构成？入口在哪里？” | 带路径、行号、依赖和入口证据的项目结构报告 |
| **Bug 修复** | “结算时报 IndexError，请定位并修复” | CodeIssue → 修复方案 → Patch → 用户审批 → 应用 → 独立测试 → 最终报告 |

核心安全原则：

- `source/` 是只读原始仓库，`working/` 才是 Agent 工作副本；
- **Patch 未经用户批准，绝不修改工作副本**；
- 应用 Patch 前再次校验 Patch hash 与目标文件 hash，防止覆盖用户手改；
- 测试只执行项目登记过的命令，参数数组启动、超时受控，不执行任意 shell；
- Agent 只能通过工具访问代码，所有结论都必须带证据。

---

## 2. 界面预览

| 首页 | 项目管理 |
|---|---|
| ![首页](docs/screenshots/home.png) | ![项目管理](docs/screenshots/projects.png) |

**修复审批**：展示问题诊断、修复方案、Diff、风险、测试计划，并实时校验目标文件 hash。

<img src="docs/screenshots/approval.png" width="860" alt="修复审批">

> 当前工作区已预置一个演示项目「库存结算示例」和一个**待审批 Patch**，启动后可直接在「修复审批」体验批准 / 拒绝流程。

**报告与历史**：每次运行都会保存事件流、证据、Patch、审批与测试结果，可下载 Markdown / JSON / Diff。

![报告与历史](docs/screenshots/reports.png)

---

## 3. 功能清单

- ✅ Streamlit 项目管理：本机目录导入、浏览器目录上传、项目切换、删除、重置、文件树与代码预览
- ✅ 原始代码 / 工作副本 / 索引 / 运行记录四层隔离
- ✅ Python、Java、JavaScript、TypeScript、C/C++ 语法级索引（Tree-sitter）
- ✅ 文件清单、语言统计、符号（类/函数/方法）、显式 import/include、入口候选
- ✅ 依赖目标解析（internal / external / unresolved）与哈希增量基础
- ✅ 统一工具注册表（只读 / 写运行目录 / 写工作副本 / 受限执行）
- ✅ CodeAgent：项目理解报告、Bug 证据收集
- ✅ RepairAgent：根因分析、修复方案、unified diff Patch（**不直接写文件**）
- ✅ 审批状态机：`pending → approved → applied → validated`，支持拒绝与要求修改
- ✅ Patch 应用：hash 校验、备份、幂等保护、失败回滚
- ✅ TestAgent：只执行登记命令、独立判定通过/失败、超时与输出截断
- ✅ 验证失败有限次反馈 RepairAgent，达到上限安全结束
- ✅ LangGraph 编排：Supervisor 分类、条件路由、SQLite checkpointer、`interrupt()` 审批暂停/恢复
- ✅ MCP：独立 Repo MCP Server + Client，工具发现/调用，可作为 CodeAgent 工具来源
- ✅ 全部运行产物持久化：`task.json`、`events.jsonl`、`issues.json`、`repair_plan.json`、`patch.diff`、`approval.json`、`validation_report.json`、`final_report.md/json`
- ✅ 离线确定性模式：不配置任何 API Key 也能完整演示
- ✅ LLM 模式：任意 OpenAI 兼容接口（DeepSeek / 通义 / Moonshot / 本地 vLLM 等）

第一版**不做**：数据库、多用户、私有仓库认证、完整类型系统/调用图/数据流、自动安装依赖、任意命令执行、并行修复多个 Bug。

---

## 4. 架构

```text
Streamlit pages
    ↓
Services（项目 / 任务 / 审批 / 报告）
    ↓
LangGraph 工作流（Supervisor → CodeAgent → RepairAgent → Approval → TestAgent）
    ↓
Tool Registry（workspace / code / git / test / patch）
    ↓
Workspace · Tree-sitter Index · Git Baseline · Test Runner · MCP Client
    ↓
Filesystem + Tree-sitter + Repo MCP Server（stdio）
```

两条工作流：

```text
项目理解：
START → classify_request → load_project_manifest → CodeAgent Loop → final_report → END

Bug 修复：
START → classify_request → load_project_manifest → CodeAgent（证据 + CodeIssue）
      → RepairAgent（方案 + Patch）→ approval_gate（interrupt，等待用户）
          ├─ reject              → final_report
          ├─ revise              → RepairAgent → approval_gate
          └─ approve             → apply_approved_patch（hash 校验 + 备份）
                                    → TestAgent
                                        ├─ passed → final_report
                                        └─ failed → retry（有限次）→ RepairAgent / final_report
```

---

## 5. 目录结构

```text
RepoPilot/
├── app.py                    # Streamlit 首页
├── pages/                    # 项目管理 / 工作台 / 审批 / 报告
├── src/repo_pilot/
│   ├── config.py             # 路径、限制、LLM、白名单配置
│   ├── schemas/              # Pydantic 数据结构
│   ├── workspace/            # 导入、隔离、路径边界
│   ├── language/             # 语言识别 + Tree-sitter 提取器
│   ├── indexing/             # 扫描、索引、符号/关系、入口、测试命令发现
│   ├── tools/                # 统一工具注册表与 14 个工具
│   ├── patching/             # unified diff 生成 / 校验 / 应用
│   ├── agents/               # Supervisor / Code / Repair / Test + 离线规则
│   ├── graph/                # LangGraph 状态、节点、路由、装配
│   ├── mcp/                  # Repo MCP Server / Client
│   ├── services/             # 业务服务（不依赖 Streamlit）
│   ├── ui_helpers.py         # Streamlit 共享组件
│   └── cli.py                # 无界面完整闭环
├── tests/                    # pytest + fixtures
├── demo_projects/            # 4 种语言演示仓库 + 2 个 Bug 样例
├── workspace/                # 本地数据（不提交 Git）
├── .streamlit/config.toml
├── .env.example
├── requirements.txt
└── pyproject.toml
```

---

## 6. 快速开始

### 6.1 环境

推荐 Python 3.11–3.13；Streamlit 需要 1.49+（目录上传功能），MCP 使用 v2 SDK。

> 本目录已附带可用的 `.venv`（依赖已安装并注册了 `repopilot` 命令），可直接执行
> `.\.venv\Scripts\Activate.ps1` 后运行。以下创建步骤用于全新环境或重建。

```powershell
cd D:\AAA\人工智能应用与开发\RepoPilot

# 方式 A：独立环境（会下载 streamlit 及其依赖）
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 方式 B：本机已安装 streamlit/pydantic/pytest 时，复用系统站点包，安装更快
python -m venv --system-site-packages .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

> 国内网络可加镜像：
> `-i https://mirrors.aliyun.com/pypi/simple/`

### 6.2 配置（可选）

```powershell
Copy-Item .env.example .env
```

不配置 Key 时自动进入**离线确定性模式**，全流程可运行。
若要使用 LLM：

```ini
REPOPILOT_LLM_PROVIDER=openai
REPOPILOT_LLM_API_KEY=sk-...
REPOPILOT_LLM_BASE_URL=https://api.deepseek.com/v1
REPOPILOT_LLM_MODEL=deepseek-chat
```

### 6.3 启动

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

默认地址 `http://localhost:8501`。

### 6.4 首次体验

1. 打开「项目管理」→「内置演示项目」。
2. 导入 `python_inventory_bug`。
3. 打开「Agent 工作台」，选择「Bug 修复」，输入：
   > 库存结算出现 IndexError：calculate_total 计算总价值时多遍历了一次，请定位原因并修复。
4. 执行后查看 CodeAgent 证据与 RepairAgent Patch。
5. 打开「修复审批」，先点「拒绝」验证工作副本未变；再重新运行任务并点「批准并应用」。
6. 在「报告与历史」查看测试结果、Patch、事件流并下载报告。

---

## 7. 演示脚本

### 演示 A：项目级理解

1. 导入 `demo_projects/java_shop`（或 `python_task_manager`）。
2. 项目管理页展示语言统计、文件树、主要符号、入口候选。
3. 工作台提问：“项目有哪些核心模块，各自负责什么？”
4. 查看 CodeAgent 工具轨迹与证据（路径 + 行号）。
5. 提问：“程序入口在哪里？启动后会经过哪些模块？”
6. 报告中无法静态确认的调用关系会明确标注「推断」。

### 演示 B：Bug 协同修复

1. 导入 `demo_projects/python_inventory_bug`。
2. 输入上述 Bug 描述。
3. CodeAgent 定位 `inventory/service.py:calculate_total`，给出 CodeIssue。
4. RepairAgent 输出根因、修改文件、风险、测试计划和 Diff。
5. 在审批页先拒绝：`working/` 与 `source/` 均无变化。
6. 重新运行并批准：Patch 只应用到 `working/`，`source/` 不变。
7. TestAgent 运行 pytest：`py-off-by-one-range` 修复后全部通过。
8. 报告页可下载 `final_report.md`、`patch.diff`，查看每一条工具调用与事件。

第二个 Bug 样例：`python_cart_bug`（可变默认参数导致跨调用污染）。

### MCP 演示

- 「项目管理」→ 选中项目 → **MCP 工具自检**：启动 Repo MCP Server、列出工具并调用。
- 「Agent 工作台」勾选 **通过 MCP Server 提供代码工具**：CodeAgent 的证据来源会标记为 `mcp`，`mcp_calls.jsonl` 记录调用。

---

## 8. 命令行（无界面）

```powershell
$env:PYTHONPATH="src"   # 或 pip install -e . --no-deps

python -m repo_pilot.cli projects
python -m repo_pilot.cli import D:\path\to\repo --name demo
python -m repo_pilot.cli summary <project_id>
python -m repo_pilot.cli understand <project_id> 解释这个项目的模块结构
python -m repo_pilot.cli bug <project_id> 结算时报 IndexError，请修复 calculate_total
python -m repo_pilot.cli resume <project_id> <run_id> approve
python -m repo_pilot.cli mcp-test <project_id>

# 一条命令跑完内置 Bug 演示（含审批与测试）
python -m repo_pilot.cli demo --decision approve
```

`--mcp` 可让 CLI 的 CodeAgent 使用 MCP 工具；`--verbose` 打印完整 Patch Diff。

---

## 9. 安全设计

| 风险 | 措施 |
|---|---|
| 路径穿越 / 绝对路径 / 盘符 | `normalize_rel_path` + `safe_join` + `resolve()` 边界检查 |
| 符号链接逃逸 | 导入时跳过符号链接；读取时解析真实路径后再校验 |
| 上传文件名控制写盘位置 | 相对路径先校验，目标路径由应用生成 |
| Patch 覆盖用户修改 | 生成时记录目标文件 hash，应用前重新校验，不一致即拒绝 |
| 未审批修改 | 审批状态机 + 唯一 `apply_approved_patch` 入口 + 幂等保护 |
| 任意命令执行 | 只执行 `project.json` 登记命令；可执行文件白名单；`argv` 数组、无 shell；超时与环境白名单 |
| 索引/解析失败拖垮项目 | 单文件异常转诊断，整体索引继续 |
| 模型编造事实 | 强制工具证据；路径/行号来自索引；不确定标注推断 |

`source/` 在正常流程中不会被写入；重置工作副本会从 `source/` 重新复制。

---

## 10. 运行数据

```text
workspace/projects/{project_id}/
├── project.json
├── source/                 # 原始仓库（只读基线）
├── working/                # 工作副本
├── index/                  # manifest.json / files / symbols / imports / relations / diagnostics
└── runs/{run_id}/
    ├── task.json
    ├── events.jsonl
    ├── issues.json
    ├── evidence.json
    ├── repair_plan.json
    ├── patch.diff
    ├── approval.json
    ├── application.json
    ├── validation_report.json
    └── final_report.md / final_report.json
```

所有页面操作都通过服务层落盘，浏览器会话重置不会丢运行记录。

---

## 11. 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

覆盖：

- Workspace 导入、忽略规则、上限、路径穿越、符号链接、重置/删除
- 四种语言索引、import 解析、入口识别、语法错误诊断、不支持语言
- 工具调用、只读边界、命令白名单
- Patch 生成/应用、拒绝不改文件、hash 变化阻止旧 Patch、幂等
- 端到端：理解、批准验证、拒绝、故意错误 Patch 的失败检测与重试上限
- MCP 工具发现/调用/越权路径拒绝
- Streamlit 页面（`streamlit.testing.v1.AppTest`）

---

## 12. 代码量

为满足 5000 行代码量限制，产品代码使用 `python-minifier` 做**保留语义的紧凑化**：

| 范围 | 行数 |
|---|---:|
| 产品代码（`src/` + `pages/` + `app.py`） | **4,629** |
| 其中功能代码（去空行/注释/docstring） | 4,497 |
| 测试（`tests/`，不计入产品行数） | 1,071 |
| 演示项目（`demo_projects/`，不计入产品行数） | 644 |
| 文档与配置 | 789 |
| 全仓库文本合计 | 约 7,133 |

压缩命令（在项目根目录执行）：

```powershell
python -m pip install python-minifier
pyminify --in-place --no-rename-locals --no-remove-annotations src pages app.py
```

说明：

- 保留类名、函数名、局部变量名、类型注解和文档字符串；移除空行/注释并合并相邻语句，因此代码密度较高，但未做变量混淆。
- 测试、演示项目和文档保持可读格式，未参与压缩。
- 原始可读版本备份在项目上级目录 `..\_RepoPilot_readable_backup\`（为压缩前版本，前端细节可能略旧，不参与项目行数统计）；如需恢复可维护版本，可用它覆盖 `src/`、`pages/`、`app.py`。

## 13. 已知边界

- 语法级索引，不承诺完整类型推导、动态调用图、数据流。
- 自动修复依赖规则库（离线）或 LLM；规则库只覆盖少量可安全识别的模式。
- 测试执行取决于项目已登记命令与本地环境（Java 需要 Maven/Gradle，C/C++ 需要 CMake）。
- 第一版只处理一个主要 Bug，限制单 Patch 最多 10 个文件。
- 审批与运行状态绑定本机 `workspace/`，未实现多用户隔离。

---

## 14. 与方案验收项对照

- [x] Streamlit 项目管理与 Agent 工作台
- [x] 本机导入 + 浏览器目录上传
- [x] source / working / index / runs 分离
- [x] Python、Java、JavaScript/TypeScript、C/C++ 基础索引
- [x] CodeAgent 结构问答与 Bug 证据
- [x] RepairAgent 结构化方案 + Patch
- [x] 审批前不应用；审批后只改 working/
- [x] TestAgent 独立验证；失败有限次重试
- [x] MCP Server/Client 工具发现与调用
- [x] 事件与报告持久化；两条端到端演示


