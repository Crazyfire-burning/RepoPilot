# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

主要用户是需要快速接触陌生代码仓库的开发者，以及需要在课程项目或评审中展示“如何理解一个仓库”的学生与开发者。他们不想先写一段 Prompt 才能看到项目结构；他们想直接看到项目由哪些模块组成、函数如何调用、数据如何传递，再决定是否深入某个节点。

次要使用者是评审教师、同学和开发者本人。他们会检查节点是否有真实路径与行号、关系是否标明了静态解析状态，以及修复 Patch 是否经过独立审查和人工审批。

## Product Purpose

RepoPilot 是一个以**可交互代码关系模型**为核心的本地代码探索工作台。导入项目后，用户直接进入“项目探索”，查看三类彼此分开的关系：

- 架构视图：项目、目录、文件和仓库内部 import 依赖；
- Python 调用视图：函数/方法之间的静态调用关系与调用点；
- Python 数据流视图：函数参数、显式返回值和简单定义-使用关系。

LLM 只用于解释已选中的节点、模块、调用链或数据传递；没有 LLM 时，索引、图谱、节点详情和搜索仍然完整可用。

当用户需要处理一个具体 Bug 时，RepoPilot 保留辅助修复闭环：RepairAgent 生成 Patch，TestAgent 先独立审查，用户再审批，应用后由 TestAgent 执行真实测试。修复不是产品主入口。

## Positioning

RepoPilot 的差异是“可探索、可追溯的代码关系模型”，而不是“让模型写一份项目总结”或“自动改代码”：

1. **先看到结构，再问问题**：导入后直接探索，不需要写 Prompt。
2. **关系分类**：`contains`、`imports`、`calls`、`passes_argument`、`returns`、`defines/uses` 分开呈现，不混成一种线。
3. **静态分析不伪装运行时**：无法解析的调用不画成确定边；数据流标明静态线索和不确定性。
4. **LLM 只解释事实**：不能创建节点或边，不能虚构路径、行号或测试结果。
5. **修复是辅助闭环**：两个 Agent 角色分离，Patch 必须经过审查、审批、hash 校验和真实测试。

## Operating Context

- 本地 Windows 环境，通过 Streamlit 在浏览器中操作；
- Python 3.11+，项目数据保存在本机 `workspace/`；
- 项目通过本机目录或浏览器上传导入，`source/` 只读，`working/` 用于修复；
- Python 调用/数据流分析使用标准库 `ast`；架构图使用现有 Tree-sitter 索引；
- 图谱使用 Plotly 在 Streamlit 内渲染，节点选择驱动详情面板；
- 可选 OpenAI 兼容 LLM；未配置时仍可探索图谱；
- MCP 以本地 stdio 子进程运行，仅暴露只读工具；
- 运行产物继续以 JSON / JSONL / Markdown 落盘。

## Capabilities and Constraints

已确认能力：

- 多语言文件、符号、import、入口候选与索引诊断；
- 按 `contains` 父子关系树状布局的项目架构图、按 ExecutionFlow 展示的 Python 调用图和函数级基础数据流；
- `imports` 独立依赖图层，默认弱化/关闭，不参与架构树布局；
- 节点搜索、节点详情、调用者/被调用者、关系证据和源码片段；
- LLM 节点/路径解释，以及无 LLM 时的模板摘要；
- TestAgent `review_patch`：应用前独立诊断与 Diff 审查；
- TestAgent `validate_patch`：应用后执行白名单测试并形成验证报告；
- RepairAgent 诊断、根因、生成 Patch，不直接应用；
- Patch hash、目标文件 hash、审批状态机、备份/回滚和有限返工；
- RuntimeDiagnosticService：Python 版本、依赖声明、安装状态、配置、入口和用户日志检查。

第一版明确不做：

- 所有语言完整调用图、CFG/PDG/SSA、全程序数据流；
- 动态插桩、反射/动态分派的完整解析；
- 自动安装未知依赖、执行任意 shell、启动未知服务；
- React + FastAPI 重写、图数据库或向量数据库；
- 把静态关系描述成运行时轨迹。

约束：

- 架构图只画仓库内部可解析 import；第三方依赖留在文件详情；
- 调用图只处理可保守解析的 Python 调用，未知对象方法标记 unresolved；
- 数据流是静态代码线索，不代表运行时值；
- 审查/修复有最大轮次，超出后安全结束；
- 不得默认把未审查 Patch 标记为 approved；规则审查必须明确标注“非语义”。

## Evidence on Hand

- `demo_projects/`：Python、Java、JavaScript、C/C++ 演示仓库，其中两个包含可验证 Bug；
- `tests/`：56 项测试（54 passed / 2 skipped），覆盖原有回归、架构图、调用图、数据流、GraphService、RuntimeDiagnostic、审查工作流与探索页；
- `docs/screenshots/`：总览、项目、探索、审批、报告页面截图；
- 当前 `workspace/` 中有演示项目和待审批 Patch；
- `README.md`：新定位、启动、图谱视图、修复辅助闭环与已知边界。

没有可引用的真实客户、用户量、商业案例、性能 benchmark 或第三方评测数据。未来界面与文档不得编造此类证据。

## Product Principles

1. **结构先于 Prompt**：导入后先给可探索的项目结构，再考虑 LLM。
2. **关系有类型**：不同关系不同图层、颜色、线型和证据，不混合。
3. **证据先于解释**：路径、行号、调用点和解析状态来自索引或 AST；LLM 不得覆盖事实字段。
4. **静态分析透明**：resolved / partial / ambiguous / unresolved 必须可见，不把猜测画成确定边。
5. **修复是辅助且可停止**：审查、审批、hash 校验、测试和回滚共同构成安全边界。
