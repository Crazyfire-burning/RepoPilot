# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

主要用户是学生与开发者，在课程项目、大作业演示和评审场景中使用 RepoPilot。他们需要在一个界面里展示两件事：如何基于真实代码证据理解一个陌生仓库，以及如何把一次 Bug 修复从定位、审批、应用到测试验证完整走通。

次要使用者包括评审教师、同学和开发者本人；他们会检查结论是否带路径与行号、Patch 是否经人工批准、测试结果是否真实可追溯。

## Product Purpose

RepoPilot 是一个本地运行的多语言代码仓库理解与协同修复 Agent。用户导入 Python、Java、JavaScript / TypeScript 或 C/C++ 仓库后，可以用自然语言提出项目理解问题，或报告一个 Bug。

产品要交付的完整闭环是：

- 项目理解：目录、模块、类/函数、显式依赖、入口候选，全部附带代码路径与行号；
- Bug 修复：CodeAgent 收集证据，RepairAgent 生成修复方案与 Patch，用户审批后才应用，TestAgent 独立执行测试并生成验证报告。

成功意味着：演示者能在一个会话内完成“导入 → 理解 → 诊断 → Patch → 审批 → 验证 → 报告”，并且每个结论都能回到真实代码或真实测试结果。

## Positioning

RepoPilot 的差异不在于“让模型写代码”，而在于：

1. **证据先于解释**：路径、行号、符号、依赖和测试结果来自工具与索引，模型只负责组织和解释；
2. **审批是系统控制点**：未批准 Patch 不会修改工作副本，批准时再次校验文件 hash；
3. **原始仓库与工作副本隔离**：`source/` 只读，`working/` 才允许被已批准 Patch 修改；
4. **离线可演示**：没有 API Key 时使用确定性规则模式，仍能完成完整闭环。

这使 RepoPilot 区别于普通代码问答或自动改码工具：它的核心承诺是“可审查、可验证、可停止”。

## Operating Context

- 本地 Windows 开发环境，通过 Streamlit 在浏览器中操作；
- Python 3.11+，项目数据保存在本机 `workspace/`，不使用数据库或多用户服务；
- 项目通过本机目录或浏览器目录上传导入，导入后生成只读 `source/` 与可修改 `working/`；
- 支持可选的 OpenAI 兼容 LLM；不配置时自动进入离线确定性模式；
- MCP 以本地 stdio 子进程运行，只暴露只读仓库工具；
- 运行产物以 JSON / JSONL / Markdown 落盘，支持历史回看与下载；
- 典型演示包含一个预置 Bug 项目和一个待审批 Patch。

## Capabilities and Constraints

已确认能力：

- Python、Java、JavaScript、TypeScript、C/C++ 的语法级索引；
- 文件清单、语言统计、符号、显式 import/include、入口候选与诊断；
- 14 个受控工具，覆盖仓库读取、代码检索、依赖、Patch、测试与回滚；
- LangGraph 工作流，包含 Supervisor 分类、条件路由、审批中断与 SQLite 检查点；
- Patch hash 与目标文件 hash 校验、备份、幂等应用；
- 测试命令白名单、超时、输出截断、失败反馈与最大修复轮次；
- Repo MCP Server / Client 的工具发现与调用；
- Streamlit 四页界面、CLI、JSON/JSONL 运行记录。

第一版明确不做：

- 数据库、多用户、账号权限、云端托管；
- GitHub / GitLab 私有仓库认证、自动 PR；
- 所有语言的完整语义分析、精确调用图与数据流；
- 自动安装未知依赖、执行任意 shell 或启动未知服务；
- 多个 RepairAgent 并行修改同一个仓库。

约束：

- 代码与界面以本地单用户 MVP 为边界；
- 自动修复覆盖范围有限，离线规则只处理少量可安全识别的模式；
- 未登记测试命令时，验证结果必须标注为“未验证”；
- 不得把语法级推断表达为确定的运行时调用关系。

## Evidence on Hand

- `demo_projects/`：Python、Java、JavaScript、C/C++ 演示仓库，其中两个包含可验证 Bug；
- `tests/`：42 项自动化测试，覆盖 Workspace、索引、工具、Patch 审批、集成工作流、MCP 与 Streamlit 页面；
- `docs/screenshots/`：总览、项目、审批、报告页面的真实渲染截图；
- 当前 `workspace/` 中有一个预置演示项目和一个待审批 Patch；
- `README.md`：功能范围、演示脚本、命令行与已知边界。

没有可引用的真实客户、用户量、商业案例、性能 benchmark 或第三方评测数据。未来界面与文档不得编造此类证据。

## Product Principles

1. **先证据，后解释**：任何路径、行号、符号和测试结论都必须能追溯到工具输出。
2. **审批先于写入**：Patch 只能在用户明确批准后应用，且必须能检测目标文件变化。
3. **隔离与可停止**：`source/` 永远只读；失败、超时和轮次上限都必须安全结束。
4. **演示可复现**：离线模式保证没有外部 API 也能完成完整闭环。
5. **边界透明**：语法级与语义级、已解析与推断、已验证与未验证必须明确区分。
