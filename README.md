# RepoPilot

> 以**可交互代码关系模型**为核心的本地仓库探索工作台。
> 保留原有节点图与多语言索引；新增导入后的初步解析/自动修复循环、预生成节点说明、修复群聊与 CodeAgent 对话。

RepoPilot 面向需要快速接触陌生代码仓库的开发者。导入后先验证项目结构与测试，再进入探索视图：

- **架构视图**：原有 Plotly 节点图，覆盖项目文件夹、目录、文件和依赖；支持文件级/函数级两种层级。
- **运行视图**：以功能入口为单位的静态控制流图，展示函数间的调用关系、节点颜色和调用证据。
- **节点介绍**：文件、目录、函数、类和功能说明根据 AST、真实源码、调用关系预生成并缓存。
- **CodeAgent 对话**：基于当前节点/功能、命中符号、源码、README 和索引事实回答项目问题。
- **修复会话**：导入解析失败时进入群聊式 RepairAgent/TestAgent 流程，右侧查看报告、Patch 和测试结果。

原有能力继续保留：多语言索引、MCP 工具、AI 工作台、Patch 审批、报告与历史页面、项目管理均可从修复页的「更多修复入口」进入。应用入口直接进入探索页，数据流视图不再显示。

---

## 1. 产品定位

| 是 | 不是 |
|---|---|
| 可探索、可追溯的代码关系模型 | 只生成一份项目总结的聊天工具 |
| 确定性索引 + Python AST 分析 | 所有语言完整的调用图/数据流 |
| LLM 基于真实节点和源码做解释、回答 | 让 LLM 创建节点、边或行号 |
| RepairAgent + TestAgent 的修复闭环 | 自动安装依赖或任意执行代码 |
| 导入时先做初步解析，再打开视图 | 带着未验证的 Bug 直接开始探索 |

项目理解不经过 Agent Workflow：`GraphService` 直接读取索引并构建图谱；没有 LLM 时仍可完整探索、预生成结构说明和离线问答。

---

## 2. 界面

### 左侧栏

- 深色侧栏：左上角 `RepoPilot`，右上角侧栏缩回键（沿用原有面板图标）。
- 固定三个入口：**探索、修复、项目导入**；「项目导入」打开上传弹窗，不切换页面。
- 项目记录位于入口下方，参考 ChatGPT 的对话列表：只显示名称，当前项目用圆角填充高亮（不用左侧竖条）；列表与标题留出间距，可纵向滚动；悬停区域以外不展示额外说明。
- 左侧栏右边界可拖动调宽。左栏收起后，中间栏左上出现圆角胶囊（伸出键 + 当前项目名）；页面标题始终显示。
- 运行模式与数据目录两行小字说明固定在侧栏左下角，压缩行距，不占用项目记录上方的操作空间。

### 中间主栏

- 顶部显示当前功能页面名称（探索 / 修复 / 项目管理）。
- 探索页在架构视图/运行视图之间切换；架构视图再切换文件级/函数级。
- 修复页使用群聊式消息流；点击附件在右侧打开文件。
- 底部中央固定圆形向上箭头按钮，点击后在中间栏底部打开 CodeAgent 对话坞；探索页和修复页都可用。

### 右侧栏

- 探索页为讲解栏：顶部同一行是缩回键与当前节点/功能名称；内容区独立滚动。
- 修复页为文件查看器：Markdown / JSON / Diff / Python 源码按类型显示。
- 右栏左边界可拖动调宽；打开时主内容自动让出宽度，不遮挡表单或图控件。

### 项目导入弹窗与项目管理

- 左侧「项目导入」和项目管理页的「导入项目」都打开同一个居中弹窗，不离开当前页面。
- 弹窗只提供从电脑上传项目文件夹；可填写项目名称，上传后可勾选文件（超过 300 个文件时改为顶层目录/文件筛选 + 排除列表）。项目名称会与已有项目查重，重名时自动使用「（1）」「（2）」后缀。项目名称框不显示占位或说明文字；来源文件夹的图标和文字左对齐；取消和导入按钮等宽，导入按钮使用浅色主操作底色。原来的本机目录路径与内置演示项目入口不再出现在界面中。
- 项目管理页作为 legacy 入口保留，通过「修复」页的「更多修复入口」→「项目管理」进入；重建索引、重置工作副本、删除、测试命令等操作仍在。
- 导入后自动运行流水线：
  1. CodeAgent 初步解析：解析诊断 + 已登记测试/编译检查；
  2. 不通过时自动交给 RepairAgent/TestAgent，在 `working/` 内循环修复与验证；
  3. 通过后进一步解析，预生成节点/功能说明；
  4. 初步解析失败或自动修复成功时进入「修复」页；初次解析直接通过时进入「探索」页。

---

## 3. 视图

### 架构视图

- 沿用原有 Plotly 节点图，不改成文件夹树或纯文件列表。
- **文件级**：项目文件夹为根，展示目录、文件和 `contains` 结构；`显示文件依赖` 可叠加内部 import 关系。
- **函数级**：以代码文件为根，类作为中间节点，函数/方法作为叶子。
- 函数级提供紧凑文件栏：它位于探索页顶行右侧，同一个圆角框内显示当前文件名和「选择文件」按钮；点击按钮打开带目录缩进的文件树弹窗。文件树中的文件点击后进入待确认状态，点右下角「确定」才切换图根并关闭；左上角叉号/Esc/点外部取消。完整树不再占据图谱上方空间。
- 架构关系图不绘制箭头；`imports` 关系不参与树布局。
- 节点文字使用真实标识符；带下划线的文件名正确显示。

### 运行视图

- 原调用视图改名并收敛为「运行视图」；保留「功能运行」和「指定函数局部关系」两种模式。
- 顶部深度选择显示「展开深度」标签；运行模式单选与「功能运行」/「聚焦函数」选择框同行；深度选择框与模式专用选择框同列同宽对齐；函数局部关系模式不再显示额外的长说明文字。控件标签、视图标题和画布高度的间距被压缩，常见桌面高度下可不滚动看到关系证据区。
- 功能运行来自 `ExecutionFlow`：优先 `if __name__ == "__main__"` 中实际调用的函数、`__main__.py` 或 `[project.scripts]`，不随意回退到第一个函数。
- 有向图展示程序控制权在函数/方法之间的静态转移；边保留调用点、条件、循环和证据。
- 节点颜色按节点身份区分（函数/方法/类使用低饱和调色板）；图例解释颜色用途。
- 右侧先显示功能说明（模块/入口说明、静态可达函数、调用关系），再显示选中节点的特异性说明。
- 未解析的外部/动态调用只作为提示，不画成确定边。

### 数据流视图

- **探索页不再提供数据流视图入口。**
- 旧 `GraphService` 的数据流 API 与测试保留作为兼容层，但主界面不展示。

---

## 4. 节点说明与 CodeAgent

### 预生成说明

- 流水线在进一步解析阶段预生成：项目、目录、文件、函数、类与功能说明。
- 缓存位于 `workspace/projects/{project_id}/cache/explanations.json`，键包含索引令牌；重建索引后自动失效。
- 旧项目首次打开探索页时也会补齐尚未生成的说明。
- 结构说明不调用 LLM，统一使用**加粗小标题 + 分点**；没有内容的分类写「无」：
  - 项目：作用、定义的函数或类、语言构成、顶层目录、入口/测试候选；
  - 目录：作用、定义的函数或类、直接子项、入口/测试候选；
  - 文件：作用、定义的函数或类、导入、入口/测试候选、被导入；
  - 类：作用、签名、定义的方法、位置；
  - 函数/方法：作用、输入、输出、处理、直接调用、外部/未解析调用、调用者、位置；
  - 功能：功能、入口、静态可达函数、调用关系、注意。
- 当 LLM 可用时，右侧讲解提供“AI 精炼”按钮；它只重写「作用」（功能说明则重写「功能」）的小节要点，其余结构事实保持不变。调用失败时会显示错误原因，并保留结构说明缓存。

### CodeAgent 对话

- 底部圆形按钮打开位于中间栏底部的「询问 CodeAgent」对话坞，左右栏展开/收起时都保持居中；历史按项目保存在 `chat/history.json`。
- 对话使用用户/CodeAgent 头像和角色名；发送键位于输入区右下角；Enter 提交、Ctrl+Enter 换行。
- 每次提问使用当前选中节点、选中功能、问题中标识符命中的节点、功能说明、静态调用路径、项目概览和 README 摘要。
- 离线模式生成确定性、可核对的回答；LLM 模式用更丰富上下文作答，并要求给出具体函数、参数、路径和行号，不把“信息不足”作为默认结论。
- 对同一问题追踪 `calculate_total` 的示例：回答会列出位置、输入 `items`、输出 `round(total, 2)`、调用者和被调用者。

---

## 5. 修复会话

- 导入流水线的消息保存在 `pipeline/pipeline.json`，每轮保存在 `pipeline/rounds/round-N/`。
- 修复页按群聊展示：
  - CodeAgent 初步解析（通过/未通过）；
  - RepairAgent 修复方案、问题诊断、Patch Diff、TestAgent 预审查；
  - System 自动执行说明；
  - TestAgent 测试结果、验证报告、最终报告、测试命令记录；
  - CodeAgent 进一步解析报告。
- 附件按钮打开右侧文件查看器；Markdown、JSON/JSONL、Diff、Python 源码、文本均可查看。
- 导入流水线自动批准的是 `working/` 中的 Patch。原有「AI 工作台」的手动任务仍走原审批页、审批门禁和测试流程，全部保留。
- 修复页底部提供「更多修复入口」，可进入原有 AI 工作台、Patch 审批、历史报告和项目管理页面。

---

## 6. 快速开始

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
REPOPILOT_MAX_REPAIR_ROUNDS=2
```

不配置 Key 时进入离线确定性模式：索引、节点图、运行视图、预生成说明、离线 CodeAgent 回答、流水线修复与审批测试仍可使用。

---

## 7. 演示路径

### A. 导入与自动初步解析

1. 准备 `demo_projects/python_inventory_bug` 文件夹，打开左侧「项目导入」弹窗，从电脑选择该文件夹上传。
2. 流水线检查结构、测试和编译；该演示的 `calculate_total` 触发 `IndexError`。
3. RepairAgent 自动生成 Patch，TestAgent 验证；通过后进入修复页并显示群聊消息。
4. 点击「初步解析报告」「Patch Diff」「验证报告」等文件在右侧查看。

### B. 探索节点图

1. 左侧项目记录切换到刚导入的项目；进入「探索」。
2. 架构视图默认文件级：查看项目/目录/文件节点；点击节点在右侧读取文件级说明与源码。
3. 切到「函数级」：点击「选择文件」，在文件树弹窗中展开 `inventory` 并选择 `service.py`，再点「确定」；图根为文件，叶子为函数；点击函数查看输入、输出、处理、调用与调用者。
4. 搜索 `calculate_total` 并定位：页面会切到函数级并打开该节点说明。

### C. 运行视图

1. 切到「运行视图」→「功能运行」，选择以 `main()` 为入口的功能。
2. 图展示 `main → format_receipt → summarize → calculate_total/apply_discount` 等静态调用；不同函数节点使用不同颜色。
3. 点击节点，右侧在功能说明下方显示该节点在本项目中的输入、输出、处理和调用关系。

### D. CodeAgent

1. 点击页面底部圆形箭头。
2. 提问：`calculate_total 的输入和输出是什么？`
3. 离线/在线回答均基于当前节点、源码索引和 README；点击右上角关闭后再次打开仍保留历史。

### E. 原有手动修复

「AI 工作台」仍可手动输入任务：RepairAgent 生成 Patch，TestAgent 预审查，用户到「修复审批」批准后应用并测试；「报告与历史」保留运行记录。这些入口不再占用左侧固定导航，但功能和文件没有删除。

---

## 8. 架构与目录

```text
app.py / pages
  ├── app.py                   入口：直接转发到探索页
  ├── pages/1_Projects.py      项目管理（legacy，从修复页进入）
  ├── pages/2_Workbench.py     原有 AI 工作台
  ├── pages/3_Approval.py      原有 Patch 审批
  ├── pages/3_Repair.py        新修复会话（流水线群聊 + 文件查看）
  ├── pages/4_Reports.py       原有报告与历史
  └── pages/5_Project_Explorer.py 探索（原节点架构图 + 运行视图）

src/repo_pilot/
├── services/
│   ├── graph_service.py            原有架构/调用/数据流/节点服务
│   ├── explanation_service.py      预生成节点与功能说明、缓存、LLM 精炼
│   ├── pipeline_service.py         导入初步解析、自动修复循环、进一步解析
│   ├── project_chat_service.py     CodeAgent 问答与历史
│   ├── graph_explain_service.py    原有节点/路径 LLM 解释服务
│   ├── project_service.py / report_service.py / approval_service.py / task_service.py
│   └── runtime_diagnostic.py
├── file_selector.py                函数级紧凑文件栏与选择文件弹窗
├── import_dialog.py                只接受电脑上传的项目导入弹窗
├── import_ui.py                    上传筛选与导入后的流水线路由
├── qa_dialog.py                    CodeAgent 底部对话坞
├── ui_helpers.py                   主题、导航、项目记录、侧栏交互
├── visualization/plotly_graph.py   原有节点图渲染 + 函数节点配色
├── indexing/                       多语言索引、Python 调用与数据流分析
├── language/                       Tree-sitter 适配器
├── graph/                          原有审查/审批/修复工作流
├── agents/                         RepairAgent / TestAgent
├── tools/                          MCP / 只读 / Patch / 测试工具
└── workspace/                      项目副本、索引、运行产物
```

关键原则：

- `source/` 只读，`working/` 才允许被修复 Patch 修改。
- 导入流水线只自动批准 working 副本内的 Patch；手动工作台仍保留人工审批。
- 调用图只展示可保守解析的 Python 调用；不按同名函数跨文件盲目连边。
- 测试只执行登记命令，`argv` 数组、超时、输出截断、环境白名单。
- 节点说明的事实部分不经过 LLM；LLM 只在结构说明和源码证据上回答或精炼。

---

## 9. 运行数据

```text
workspace/projects/{project_id}/
├── project.json
├── source/                 # 原始只读基线
├── working/                # 工作副本
├── index/                  # files / symbols / imports / relations / diagnostics / manifest
├── cache/
│   └── explanations.json   # 预生成节点与功能说明
├── chat/history.json       # CodeAgent 对话历史
├── pipeline/
│   ├── pipeline.json       # 状态、轮次、群聊消息、附件索引
│   └── rounds/round-N/     # preliminary_report.md / test_results.json / further_analysis.md
└── runs/{run_id}/
    ├── task.json / events.jsonl
    ├── issues.json / evidence.json / repair_plan.json / patch.diff
    ├── review_result.json / approval.json / application.json
    ├── validation_report.json / test_commands.jsonl
    └── final_report.md / final_report.json
```

---

## 10. 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

当前测试：**72 collected / 70 passed / 2 skipped**（Windows 符号链接权限导致 2 个跳过）。

覆盖：

- Workspace 导入、上传筛选、忽略规则、上限、路径穿越、符号链接、重置/删除；
- 多语言索引、import 解析、入口识别、单文件解析失败诊断；
- 架构图、函数级架构、Python 调用图、基础数据流、节点详情与搜索；
- 架构图无向渲染、调用图函数节点身份配色；
- 导入初步解析、自动修复/测试循环、进一步解析、失败/通过路由；
- 节点/功能说明预生成、缓存、具体输入输出与源码事实；
- CodeAgent 离线回答、历史持久化、LLM 上送上下文；
- 原有 TestAgent 预审查 + 审批 + 应用 + 测试 + 有限返工；
- MCP 工具发现/调用/越权路径拒绝；
- Streamlit / 工作区测试，包括新修复页、探索页文件选择弹窗的待确认/确定流程、运行视图控件、搜索层级切换、导入弹窗只接受上传、上传筛选、导入重名自动编号，以及 LLM 精炼保持小节结构。

---

## 11. 已知边界

- 调用与功能运行视图是**静态控制流/调用关系**，不代表某次运行的实际执行顺序。
- 调用图目前只对 Python 做保守解析；Java/JavaScript/C/C++ 继续以多语言文件/符号级索引与文件级架构为主。
- 数据流只在服务层与旧测试中保留，探索页不再展示。
- 架构图布局只使用 `contains` 父子关系；`imports` 默认关闭且不参与坐标计算。
- 修复只处理有限范围 Bug；导入流水线最多按 `REPOPILOT_MAX_REPAIR_ROUNDS` 循环，手动任务仍受测试/审查/审批轮次约束。
- 不自动安装依赖、不执行未知启动脚本、不自动启动服务。
- 旧的 AI 工作台、审批页、报告页、项目管理页继续存在；它们不在左侧固定导航中，可从修复页的「更多修复入口」进入。
- 应用入口直接进入探索页；左侧三个固定入口指向探索、修复和项目导入弹窗。
