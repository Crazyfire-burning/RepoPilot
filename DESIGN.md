---
name: RepoPilot
description: 多语言仓库探索、初步解析与审批修复工作台
colors:
  blueprint-gray: "#ECEFE7"
  drafting-paper: "#F6F7F1"
  graphite-ink: "#1B211D"
  faded-graphite: "#5D675F"
  blueprint-rule: "#C6CDC1"
  blueprint-rule-strong: "#AEB8A9"
  pine-ink: "#1E4D3B"
  pine-hover: "#163B2D"
  pine-soft: "#DCE7DA"
  pine-soft-hover: "#CFDDCB"
  red-pencil: "#B2492F"
  aged-brass: "#C9A45C"
  sidebar-text: "#C6D0C4"
  button-ink: "#F4F6EF"
typography:
  display:
    fontFamily: "Iowan Old Style, Palatino Linotype, Book Antiqua, Palatino, Georgia, serif"
    fontSize: "2.1rem"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Iowan Old Style, Palatino Linotype, Book Antiqua, Palatino, Georgia, serif"
    fontSize: "1.9rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Iowan Old Style, Palatino Linotype, Book Antiqua, Palatino, Georgia, serif"
    fontSize: "1.3rem"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "0em"
  label:
    fontFamily: "Cascadia Mono, Cascadia Code, Consolas, monospace"
    fontSize: "0.67rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0em"
  icon:
    fontFamily: "Material Symbols Rounded, Material Icons, sans-serif"
    fontSize: "1.28rem"
    fontWeight: 400
    lineHeight: 1
    letterSpacing: "0em"
rounded:
  none: "0"
  sm: "2px"
  select: "10px"
  dialog: "14px"
  pill: "999px"
spacing:
  xs: "0.35rem"
  sm: "0.5rem"
  md: "0.8rem"
  lg: "1.5rem"
components:
  button-primary:
    backgroundColor: "{colors.pine-ink}"
    textColor: "{colors.button-ink}"
    rounded: "{rounded.sm}"
    padding: "0.25rem 0.8rem"
    height: "2rem"
  button-primary-hover:
    backgroundColor: "{colors.pine-hover}"
    textColor: "{colors.button-ink}"
    rounded: "{rounded.sm}"
    padding: "0.25rem 0.8rem"
    height: "2rem"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.sm}"
    padding: "0.25rem 0.8rem"
    height: "2rem"
  panel:
    backgroundColor: "{colors.drafting-paper}"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.sm}"
    padding: "0.65rem 0.85rem"
  nav-link:
    backgroundColor: "transparent"
    textColor: "{colors.sidebar-text}"
    rounded: "{rounded.sm}"
    padding: "0.35rem 0.55rem"
    height: "2rem"
  input:
    backgroundColor: "{colors.drafting-paper}"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.sm}"
    padding: "0.35rem 0.6rem"
---

# Design System: RepoPilot

## Overview

**Creative North Star: "The Repository Workbench"**

RepoPilot is an information surface for reading a repository and a bench for repairing it. The visual world is the existing drafting workbench: blueprint gray-green paper, graphite ink, ruled panels, one pine action color, one red-pencil risk color, and an aged-brass active mark. This reshape keeps that world and the original Plotly node graph; it changes the information architecture around them.

The workbench now has three fixed navigation entries (**探索 / 修复 / 项目导入**) and a ChatGPT-style project record list in the dark left rail. The center field is the page itself. The right rail is either a node explanation rail in 探索 or a file viewer in 修复; it reserves layout width, has a draggable left edge, and scrolls independently. A small circular CodeAgent control sits at the bottom center of the field and opens a bottom-docked conversation in the same center column.

The layout borrows from a notebook rather than a dashboard: a project name in the rail, a page name at the top of the field, and detail that opens beside the work. The import pipeline is visible as a group chat with report files, not as a dashboard of counters. The primary memorable element remains evidence: code paths, line numbers, Patch diffs, test output, and node identities.

**Key Characteristics:**
- Blueprint gray-green paper with a graphite inverted rail.
- Pine Ink for primary actions and link states; Aged Brass for active marks; Red Pencil for risk and failure.
- Serif mastheads, sans controls, mono for paths, IDs, counts, and machine facts.
- Original Plotly node graph for architecture; directed graph for the static control-flow view.
- Small, low-contrast paper fields; dense but readable metadata.
- A right-hand evidence rail with a soft shadow and a hard inner rule.
- Group-chat repair narrative with role labels and file attachments.
- Exactly three navigation entries; all other legacy pages remain reachable without taking rail space.

## Colors

A cool drafting palette: paper, graphite, pine, and a pencil red that behaves like an annotation, not decoration.

### Primary
- **Pine Ink**: primary buttons, page links, active tab underlines, the CodeAgent round control, and the one action a view wants the user to take.
- **Deep Pine Hover**: primary button and round-control hover only.

### Secondary
- **Red Pencil**: pending approval counts, risk notes, rejection, and failure states. It is not a brand wash.
- **Aged Brass**: the 2px left rule on the active sidebar item. Project records use only a rounded low-alpha paper-toned fill; the active sidebar row also carries that fill so the current location remains visible against the dark rail.

### Neutral
- **Blueprint Gray-Green**: page field.
- **Drafting Paper**: panels, fields, project/repair message surfaces, and the right rail.
- **Graphite Ink**: body text, mastheads, sidebar surface, and primary borders.
- **Faded Graphite**: captions, supporting copy, status labels, and metadata.
- **Blueprint Rule**: default hairline between rows, tabs, and sections.
- **Strong Blueprint Rule**: panel outlines, table frames, and functional block boundaries.
- **Muted Sage**: sidebar navigation text at rest.

### Named Rules
**The Ruled-Paper Rule.** Depth comes from a 1px rule or a tonal paper change. The right evidence rail is the one authored exception: it is a fixed paper panel with a soft left-shadow so it reads as a surface beside the work, not a floating card.

**The Red Pencil Rule.** Red Pencil is limited to risk, pending, rejection, and failure. If everything is urgent, nothing is.

**The Inverted Rail Rule.** The left navigation rail is always Graphite Ink. The paper field never extends into it.

## Typography

**Display Font:** Iowan Old Style (with Palatino Linotype, Book Antiqua, Georgia, serif)  
**Body Font:** Segoe UI Variable (with Segoe UI, system-ui, sans-serif)  
**Label/Mono Font:** Cascadia Mono (with Cascadia Code, Consolas, monospace)

**Icon Font:** Material Symbols Rounded / Material Icons, used only for the documented material icon glyphs; never as body, label, or display text.

The serif voice sets page titles, section titles, and the product name. Sans carries navigation, fields, actions, and chat text. Mono marks paths, node signatures, line ranges, tool commands, and status tokens. Model-generated prose never gets display type.

### Hierarchy
- **Display** (600, 2.1rem/1.15): page masthead only.
- **Headline** (600, 1.9rem/1.2): page-level serif headings.
- **Title** (600, 1.3rem/1.3): section headings and node explanations.
- **Body** (400, 0.875rem/1.55): controls, chat, report text.
- **Label** (400, 0.67rem/1.5, mono): status labels, metadata, run IDs, paths, counts.

### Named Rules
**The Two-Voice Rule.** Serif never sets a button label; sans never sets a masthead. Mono appears only for machine facts.

**The Quiet Metadata Rule.** Metadata is smaller and grayer, never bolder than the action it describes.

## Layout

The app keeps its left-aligned workbench skeleton. The sidebar is a Graphite rail (Streamlit native width, 300px at the default browser size, resizable from its right edge) with:
- a brand row: product name left, rounded collapse control right;
- three fixed icon+label navigation links;
- a project record list, scrollable within the remaining height, names only, active row highlighted;
- operating facts pinned to the lower-left of the rail as two compact two-line notes, with 1.35 line-height and a small gap between them.

When the rail is collapsed, a **rounded pill** at the top-left of the field combines the expand control and current project name. The page name remains in the center field. The pill is the one authorized floating capsule.

The center field carries the current page title at the top edge. The 探索 page uses one compact top control row (view mode; architecture level or run depth; the current-file selector in function-level architecture), a run-mode row in run view, search/focus, then the original Plotly node canvas. The 修复 page uses a role-labelled message stream with attachments. 项目导入 is a centered upload dialog opened from the rail; the former project-management page is a legacy screen reached from 修复 →「更多修复入口」.

### Right Evidence Rail
- **探索**: a paper rail for node/function explanation. Header row: round close control at the top-left, node name beside it. The rail has a draggable left edge and its own scroll.
- **修复**: the same geometry, replaced by a file viewer for attachments (Markdown, JSON/JSONL, diff, Python, text).
- The rail is 450px (exploration) or 460px (repair) by default, resizable and collapsible. The center field reserves matching right padding; content never runs underneath it. Its left-edge drag grip is rebound to the current panel after Streamlit reruns, so resizing remains available after view or selection changes.
- The rail sits above the field with a soft left shadow and a 1px strong rule. It is not a card: no rounded corners, no inset margins.

### Project Exploration Layout
This is the product's primary workspace. Architecture view uses the original Plotly node graph and its hierarchy:
- **文件级**: project folder → directories → files; `imports` are an optional dependency layer, default off and not part of the tree coordinates;
- **函数级**: selected source file → classes → functions/methods; the compact current-file selector sits at the right end of the top control row and opens the file-picker dialog instead of an always-expanded tree.

Run view is organized around function-entry `ExecutionFlow`s and keeps a local-function-neighborhood mode explicitly labelled as local. Architecture edges are drawn without arrowheads; run edges are directed. Dataflow is not a view.

### Responsive Notes
At narrow desktop widths the sidebar may collapse through its rail control; the center field keeps its own page title. The right rail can be collapsed. The user's stored project selection and per-project view state remain separate. On very narrow viewports the project record list scrolls and the center field prioritizes the graph/canvas over auxiliary explanation.

### Named Rules
**The Rail Rule.** Evidence sits to the right of the work, never underneath it. If a rail is open, reserve space for it.

**The Three Entries Rule.** The left rail exposes only 探索, 修复, 项目导入. Other legacy screens are reached from the repair page's "更多修复入口", not by adding more rail entries.

**The Edge Rule.** Page titles sit at the top edge of the work field, not inside a centered hero or a decorative card.

## Elevation & Depth

The system is mostly flat: tonal paper, 1px rules, and the dark rail separate regions. Four authored exceptions:
- the right evidence rail uses a soft shadow to separate a moveable surface from the field;
- the CodeAgent dock uses a broad, soft shadow to separate the bottom conversation surface from the graph;
- the CodeAgent round control uses a small lift shadow so it remains legible over the graph canvas.
- the file-picker and project-import dialogs use a centered soft shadow because they are modal surfaces above an inert page.

Do not add shadows to ordinary panels, buttons, fields, project records, or chat messages.

### Named Rules
**The Evidence-Rail Rule.** Only the right rail, CodeAgent dock, and centered modal dialogs may use a broad shadow. All other depth is a rule or a paper-tone change.

## Shapes

- Controls, fields, panels, chat cards, and standard file buttons use a 2px radius; project records, file-selection surfaces, and import-dialog boxes/actions use 10px; centered modal dialogs use 14px.
- Tabs are square.
- The sidebar-collapse pill, the detail-toggle control, the right-rail close control, and the CodeAgent button are circular/999px by explicit brief.
- File-picker rows use flat 10px hit rows; icons are material folder/code/file glyphs, never emoji.
- Streamlit's native radio/checkbox controls remain untouched.

The workhorse silhouette is a ruled horizontal band or a full-width chat row; the only floating objects are the required round controls, the collapsible project pill, and the bottom CodeAgent dock.

## Components

### Buttons
- **Shape:** 2px radius for standard actions, 1px border, minimum height 2rem, 0.25rem × 0.8rem padding. File-selection confirmation, file-picker rows, and import-dialog actions use the 10px selection radius.
- **Primary:** Pine Ink background, Paper White text. One decisive action per task region.
- **Hover:** deep pine; no lift, scale, glow, or shadow.
- **Secondary:** transparent field, Graphite Ink border and text; hover shifts border and text to Pine Ink.
- **Focus:** 2px Pine Ink outline with 2px offset; never removed.
- **Icon controls:** round 2.15–2.75rem; behavior and labels in `title`/`aria-label`.

### Inputs / Fields
- **Style:** Drafting Paper field, 1px Blueprint Rule border, 2px radius, 0.35rem × 0.6rem padding, Graphite Ink text.
- **Contrast:** field backgrounds stay close to the page; do not use pure white for selects, search, or option lists.
- **Focus:** 2px Pine Ink outline with 1px offset; field border darkens.
- **Search:** rounded search field in the graph toolbar, but still on the paper field.
- **Upload filter:** an editable table of files (name, include checkbox, size, path); when over 300 files a top-level selection and exclude-list replace the long table. The table uses the same paper field and rule language.

### Panels / Functional Containers
- **Corner Style:** 2px radius (chat cards use 2px).
- **Background:** Drafting Paper on Blueprint Gray-Green.
- **Border:** 1px Strong Blueprint Rule; no shadow except the right rail.
- **Use:** one panel per function; avoid a page of identical floating cards.

### Navigation
- **Rail:** Graphite Ink, persistent, Streamlit native width.
- **Labels:** three fixed entries: 探索, 修复, 项目导入, each with a small line icon and Chinese label.
- **Default:** Muted Sage text; icon carries the same color; 2px transparent left rule.
- **Hover:** text/icon become white; subtle white overlay; no lifted button.
- **Active:** white text/icon, 2px Aged Brass left rule, low-alpha white fill. The fill is required so the active row stays legible against adjacent project records.
- **Collapse:** custom round toggle at the top-right of the rail; uses the original panel icon. When collapsed, the round project pill appears.

### Project Records
- Label: 项目记录; small, muted mono-like caption.
- Rows: project name only, left aligned, single line, ellipsis; 10px radius; no path/status clutter.
- Active: low-alpha light fill inside the 10px rounded row, no left vertical rule. A clear gap separates the label from the first record.
- The list owns its scroll: right-side scrollbar, stable gutter; height leaves room for the rail's lower operating notes.
- Clicking a row changes the global selected project and reruns the current page; the rail is the navigation model.

### Project Pill
- Appears only when the rail is collapsed.
- Contains the expand glyph and current project name in one 999px-radius outline.
- Paper surface, dark ink, 1px strong rule, 2rem minimum height; it sits at the top-left of the center field.

### Project Import Dialog
- The rail's 项目导入 control and the management page's 导入项目 button both open one centered 14px panel on Drafting Paper, with a soft modal shadow. The rail never navigates to an import page.
- The dialog is upload-only: project name, one 10px rounded 来源文件夹 frame, the existing upload file filter in an expander, and right-aligned 取消 / 导入并建立索引 actions. The 选择文件夹 button sits inside the source frame; the inner uploader dropzone is borderless so the frame, not a second nested rectangle, is the upload box. The title/caption block is tightened so the two header lines are not separated by the default dialog padding. There is no local path field and no built-in-demo entry.
- Project names are checked against existing workspace names. A duplicate receives a full-width （1）, （2）, … suffix. The project-name field has no placeholder or helper caption; the 选择文件夹 icon and label are left-aligned inside the source frame; the 取消 and 导入并建立索引 buttons are the same width, with the import action using the light pine primary fill (`pine-soft`) rather than the dark primary fill.
- Import succeeds into the normal pipeline; the dialog clears before routing to 修复 or 探索. Closing the dialog clears the opening flag so it cannot reappear after a rerun.
- The management page (`pages/1_Projects.py`) is a legacy screen reached from 修复 →「更多修复入口」→ 项目管理. It keeps rebuild, reset, delete, MCP self-check, and test-command operations.

### CodeAgent Control and Dock
- A 2.75rem round Pine Ink button at the bottom center of the viewport, with an upward arrow and a screen-reader label.
- The control opens a 14px-radius Drafting Paper dock at the bottom of the middle column; it uses `--rp-center-x/--rp-center-width` so it stays centered when either side rail is open, resized or collapsed. The round control is hidden while the dock is open.
- The dock uses a serif title, sans role labels, material/monogram avatars for 你 and CodeAgent, and Markdown answers. Each role name is inside the same Markdown block as its content, so the negative spacing Streamlit applies inside chat messages cannot overlap them.
- The composer is a single bottom row: textarea on the left, circular send control on the bottom-right. Enter submits; Ctrl+Enter (and Shift+Enter) inserts a newline. The close control at the top-right dismisses the dock and restores the round control.
- Reopening or a page rerun keeps the conversation history but never leaves the dock state stuck.

### File Selector (function-level architecture)
- The graph-facing selector sits at the right end of the 探索 top control row and is one 10px rounded Drafting Paper frame: the 当前文件 label and basename on the left, and the 选择文件 button inside the frame on the right. There is no always-open tree above the canvas.
- The button opens a large centered 14px 选择文件 dialog. Its tree is indented by directory depth (VS Code containment logic, not VS Code styling), directories precede files, and folder/folder-open material icons show the expansion state. Rows are flat, left-aligned, 10px hit rows, transparent until hover; the pending file gets a low-alpha fill, never a Pine outline.
- Clicking a folder expands/collapses in place. Clicking a file sets a pending selection and updates the caption, but does not close the dialog. The bottom-right 确定 button commits the pending file, closes the dialog, sets the graph root, and updates the current-file field. The top-right X, Esc, and outside click cancel without changing the current file. The confirm button uses the same 10px rounded selection style as the selector.

### Graph Controls
- View mode: 架构视图 / 运行视图.
- Architecture level: 文件级 / 函数级.
- Run mode: 功能运行 / 指定函数局部关系.
- Run-view depth keeps its 展开深度 label. The depth selector and the mode-specific selector (功能运行 or 聚焦函数) share the same right-hand column and width, so they align across 功能运行 and 局部函数关系; the run-mode radio and the mode-specific selector share one row. The local-function mode no longer adds a long explanatory caption.
- Explorer control labels, the graph title and the page mast use compressed line spacing; the Plotly canvas is 530px high so the run view fits a standard desktop workbench without a vertical scroll for the evidence section.
- Search field: function, file, or directory; search results can switch the architecture level and select the node.
- 查看关系证据: a flat select that opens the evidence list for the selected graph edges.

### Node Explanation Rail
- Header: round close button, serif node/function name, mono file path, line range, kind.
- Flow context (run view): entry function, module description, static reachable symbols, call relationships.
- The explanation is always bold subheadings followed by bullet lists; a section with no fact renders a single 无 bullet. Formats by node kind:
  - 项目: 作用、定义的函数或类、语言构成、顶层目录、入口 / 测试候选;
  - 目录: 作用、定义的函数或类、直接子项、入口 / 测试候选;
  - 文件: 作用、定义的函数或类、导入、入口 / 测试候选、被导入;
  - 类: 作用、签名、定义的方法、位置;
  - 函数/方法: 作用、输入、输出、处理、直接调用、外部/未解析调用、调用者、位置;
  - 功能: 功能、入口、静态可达函数、调用关系、注意.
- The explanation is pre-generated and cached; the UI reads it without regenerating. An LLM refine action appears only when a model is configured; it rewrites only the 作用 (or 功能) bullets and keeps the section skeleton.
- Source excerpt remains a collapsed expander below the explanation. File properties, top-level definitions, imports, callers/callees, and relation evidence are already the explanation sections, so they are not repeated as loose captions below it.

### File Viewer (repair)
- Header: round close button and filename.
- File type determines renderer: Markdown, JSON/JSONL, diff, Python/code, or plain text.
- The path and size sit below the filename in mono. It is the only read surface on the repair page; it does not replace the original approval page.

### Repair Group Chat
- Message rows: role letter avatar (C/R/T) + role label + title + body + attachment buttons.
- The message header owns the avatar's full height; the body and attachments start below it, so the role avatar never overlaps the message text.
- CodeAgent, RepairAgent, TestAgent and System are visually distinct by role label, not by decorative color floods.
- TestAgent messages use Red Pencil for failures and pine for passes; System messages are muted mono notes.
- File buttons use a file icon and the filename; selecting one opens the right file viewer.
- The "更多修复入口" expander keeps the legacy AI 工作台, 审批, 报告, and 项目管理 pages reachable without adding rail entries.

### Tabs
- 1.25rem gap, 0.35rem vertical padding, 0.84rem sans labels.
- Active tab: Pine Ink text with a 2px Pine Ink underline. Inactive: Faded Graphite, no fill.

### Tables
- Flat surface, 1px Strong Blueprint Rule frame, no shadow, no rounded corners.
- Header and rows use the sans body; numeric/ID columns may use mono.
- No zebra striping.

### Approval Gate (legacy manual repair)
The existing manual repair approval page keeps its hash status and approve/reject controls above the diff. The import pipeline auto-approves only its working-copy repairs, and its 修复 page is a group chat, not this gate.

### Project Explorer
Architecture positions are computed recursively from `contains` edges as a left-to-right tree; `imports` are a separate, default-off layer and never influence coordinates. The original Plotly graph remains. Function-level architecture swaps file leaves for class/function nodes under a file root. Architecture edges are undirected; run edges are directed. Running flows are organized around function-entry `ExecutionFlow`s; the local function mode is labeled as local.

The root canvas stays on Drafting Paper; Pine Ink marks resolved call relationships, muted rules mark includes/contains, brass is used for the active node/edge emphasis, and Red Pencil is reserved for failed/partial relationships. The "dataflow" view is gone.

### Graph Node Detail
This is a document card, not a dashboard. The top of the rail is the name; the pre-generated explanation is the primary content. AI refinement is a secondary action and must be labelled as a model action.

- The header uses one compact metadata line (kind, path/range, language, lines, size, or counts) instead of stacked duplicate file-property rows. File-level explanations do not repeat the file properties.
- Source excerpt stays in a collapsed expander. Callers, callees, imports, and relation evidence are the structured explanation sections; they are not repeated as loose captions below it. File/directory/project nodes suppress containment-only noise.
- Raw signature and docstring are not repeated in the rail when the generated explanation already carries the same facts.
- Selection is a single authored state: the server-side node is enlarged and ringed immediately after the first click. Plotly's native selected-point dimming is neutralized so a second click does not add another highlight layer.
- AI refinement rewrites only the role bullets and preserves the section skeleton; a failed call reports the failure and leaves the last structured cache available.

### Page Links
Serif at 1.05rem, Pine Ink, no arrow glyph. Hover adds a 1px Pine Ink underline. Labels are outcome verbs or plain page names — 导入仓库, 发起任务, 审批 Patch — not marketing phrases.

## Do's and Don'ts

### Do:
- **Do** keep the backdrop Blueprint Gray-Green and functional panels Drafting Paper.
- **Do** use Pine Ink for the one primary action and for link states.
- **Do** use 1px rules and paper-tone changes to separate regions.
- **Do** set mastheads in the serif stack and section titles at 1.3rem/600.
- **Do** use mono only for IDs, paths, counts, node signatures, and machine status.
- **Do** reserve Red Pencil for pending, risk, rejection, and failure.
- **Do** put approval before the diff on the legacy approval page.
- **Do** keep the left rail Graphite Ink, with icon+label navigation, active fill, and 2px Aged Brass rule.
- **Do** reserve space for the right rail when it is open; never lay controls or the graph under it.
- **Do** keep pre-generated explanations concrete: identifier, input, output, processing, callers, path, lines.
- **Do** show repair evidence as files attached to role messages, and keep the original legacy pages reachable.

### Don't:
- **Don't** replace the original node graph with a file tree or a card list.
- **Don't** add a dataflow view.
- **Don't** add more than the three fixed rail entries; use the repair-page links for legacy screens.
- **Don't** add gradients, glows, glass, or decorative floating cards outside the required round controls and pill.
- **Don't** use the old SaaS blue, violet, or generic dashboard accents.
- **Don't** turn panels into rounded cards with identical padding and soft shadows.
- **Don't** hide controls under the right rail.
- **Don't** use emoji or decorative icon stickers; use simple line/material glyphs where requested.
- **Don't** use all-caps tracked labels or decorative eyebrow text above headings.
- **Don't** add numbered markers unless the content is an actual sequence.
- **Don't** use Red Pencil for ordinary emphasis or decoration.
- **Don't** change the original multi-language, MCP, approval, reporting, or manual-agent features while reshaping the shell.
