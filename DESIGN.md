---
name: RepoPilot
description: 多语言仓库理解与审批修复工作台
colors:
  blueprint-gray: "#ECEFE7"
  drafting-paper: "#F6F7F1"
  graphite-ink: "#1B211D"
  faded-graphite: "#5D675F"
  blueprint-rule: "#C6CDC1"
  blueprint-rule-strong: "#AEB8A9"
  pine-ink: "#1E4D3B"
  pine-hover: "#163B2D"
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
rounded:
  none: "0"
  sm: "2px"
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
    rounded: "{rounded.none}"
    padding: "0.2rem 0.55rem"
    height: "1.75rem"
  input:
    backgroundColor: "{colors.drafting-paper}"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.sm}"
    padding: "0.35rem 0.6rem"
  ledger:
    backgroundColor: "transparent"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.none}"
    padding: "0.5rem 0.8rem"
  flow:
    backgroundColor: "transparent"
    textColor: "{colors.graphite-ink}"
    rounded: "{rounded.none}"
    padding: "0.55rem 0.8rem"
---

# Design System: RepoPilot

## Overview

**Creative North Star: "The Repository Workbench"**

The name comes directly from the confirmed product description: an information surface for reading a repository, and a bench for repairing it. The system treats both as pages from the same engineering record: blueprint gray-green paper, graphite ink, ruled panels, and one alert pencil kept for decisions that carry risk.

The workbench is dense but unhurried. A dark graphite rail holds navigation and operating context; the paper field holds a serif masthead, a four-column status ledger, and bordered functional panels. Serif type gives the page the authority of a document; sans-serif controls keep actions plain; monospace appears only where the content is a machine fact — run IDs, paths, counts, states.

The confirmed component mood is a hybrid: tactile paper panels and dense terminal rows. Tactility comes from paper tone, 1px rules, and ruled bands; density comes from compact rows and metadata that sits close to its action. Motion is Streamlit-native; this system adds no custom animation layer.

Nothing floats. Depth is tonal and linear: `drafting-paper` panels sit on `blueprint-gray`, separated by `blueprint-rule` hairlines and `blueprint-rule-strong` borders. There are no drop shadows, gradients, glossy cards, pills, or decorative icon badges. The memorable moment is the approval gate: a hash check, a red-pencil warning vocabulary, and three decisive buttons placed before the evidence.

**Key Characteristics:**
- Blueprint gray-green paper with a graphite inverted rail.
- One pine action color, one red-pencil signal color, one aged-brass navigation mark.
- Serif mastheads; sans controls; monospace for machine facts.
- Flat, ruled, 2px-radius panels; no shadows.
- Dense operational rows and a four-step ledger language.
- Approval-first ordering on the repair surface.

## Colors

A cool drafting palette: paper, graphite, pine, and a pencil red that behaves like an annotation, not decoration.

### Primary
- **Pine Ink**: primary buttons, page links, active tab underlines, and the one action a view wants the user to take.
- **Deep Pine Hover**: primary button hover only.

### Secondary
- **Red Pencil**: pending approval counts, risk notes, rejection and failure states. It marks a decision or a hazard; it is not a brand wash.
- **Aged Brass**: the 2px left rule on the active sidebar item. No background fill.

### Neutral
- **Blueprint Gray-Green**: page field and the light paper behind every panel.
- **Drafting Paper**: bordered functional panels, forms, and input fields.
- **Graphite Ink**: body text, mastheads, sidebar surface, and primary borders.
- **Faded Graphite**: captions, supporting copy, ledger labels, and metadata.
- **Blueprint Rule**: default hairline between rows, tabs, and sections.
- **Strong Blueprint Rule**: panel outlines, table frames, and functional block boundaries.
- **Muted Sage**: sidebar navigation text at rest.

### Named Rules
**The Ruled-Paper Rule.** Depth comes from a 1px rule or a tonal paper change. Never use a drop shadow to lift a panel.

**The Red Pencil Rule.** Red Pencil is limited to risk, pending, rejection, and failure. If everything is urgent, nothing is.

**The Inverted Rail Rule.** The sidebar is always Graphite Ink. The paper field never extends into the navigation rail.

## Typography

**Display Font:** Iowan Old Style (with Palatino Linotype, Book Antiqua, Georgia, serif)  
**Body Font:** Segoe UI Variable (with Segoe UI, system-ui, sans-serif)  
**Label/Mono Font:** Cascadia Mono (with Cascadia Code, Consolas, monospace)

**Character:** An engineering document with a human hand: serif mastheads and section titles carry authority, the sans body keeps controls readable at speed, and the mono face gives IDs, paths, and statuses the precision of a stamped label.

### Hierarchy
- **Display** (600, 2.1rem/1.15, letter-spacing -0.02em): page masthead only. It is the title of the record, not a marketing headline.
- **Headline** (600, 1.9rem/1.2): standalone Markdown page headings; same serif voice as display.
- **Title** (600, 1.3rem/1.3): section headings such as 启动, 最近运行, 当前项目.
- **Body** (400, 0.875rem/1.55): controls, descriptions, table content; line length capped near 76ch.
- **Label** (400, 0.67rem/1.5, mono): ledger labels, status metadata, run IDs, paths, and counts. Never use it for paragraphs.

### Named Rules
**The Two-Voice Rule.** Serif never sets a button label; sans never sets a masthead. Mono appears only for machine facts.

**The Quiet Metadata Rule.** Metadata is smaller and grayer, never bolder than the action it describes.

## Layout

The page is a single left-aligned workbench. A persistent graphite sidebar holds the wordmark and navigation; the main field is capped at 1360px and uses 1.5rem side padding with 0.45rem top padding. The masthead sits directly under the top edge, followed by a four-column status ledger, two-column work panels, and full-width ruled strips.

Density is compact: 0.35rem vertical gaps, 0.5–0.8rem internal padding, and 2px panel radii. Primary actions are never centered in a hero; they are placed at the start of the task panel or above the evidence they approve. Left alignment is absolute.

The grid language is explicit:
- four equal columns for the status ledger and workflow strip;
- 1.05:1 for the overview task and recent-run columns;
- three columns for project structure (directories, entrypoints, test commands);
- one full-width approval gate above the diagnostic details.

At 900px and below, the status ledger, workflow strip, and project strip collapse to two columns, and the masthead drops to 1.7rem. The sidebar collapses through Streamlit's native control; no custom drawer is introduced.

### Project Exploration Layout
The primary surface uses three columns: controls and legend (0.75), graph canvas (2.2), and node detail (1.15). At 900px the controls stack above the canvas; the graph must not become the only path to a file — search and the node detail list remain available.

### Named Rules
**The One Gate Rule.** A task view has one primary action. In repair, that action is approval; everything else is secondary.

**The Edge Rule.** Page titles sit at the top edge of the work field, not inside a centered hero or a decorative card.

## Elevation & Depth

The system is flat. There are no box shadows, no blurred glows, no glass, and no gradients. Depth is conveyed by three devices only: the inverted graphite sidebar, drafting-paper panels against the lighter blueprint field, and the contrast between `blueprint-rule` hairlines and `blueprint-rule-strong` panel outlines.

### Named Rules
**The No-Shadow Rule.** If a region needs more emphasis, change paper tone or add a 1px rule. A shadow is a failure of the rule system.

## Shapes

The form language is drafting-sheet geometry. Controls, inputs, panels, and tables use a 2px radius; strips, tabs, and ledger cells are square. Borders are 1px. There are no pills, floating capsules, blob shapes, or nested rounded cards. The only circular forms are Streamlit's native radio/checkbox controls, left untouched.

The repeating silhouette is a ruled horizontal band: a full-width top and bottom rule, evenly divided cells, a small mono label, and one serif or sans value.

## Components

### Buttons
- **Shape:** 2px radius, 1px border, minimum height 2rem, 0.25rem × 0.8rem padding.
- **Primary:** Pine Ink background, Paper White text, Pine Ink border. Used once per task region for the decisive action.
- **Hover:** deep pine background; no lift, scale, glow, or shadow.
- **Secondary:** transparent field, Graphite Ink border and text; hover shifts border and text to Pine Ink.
- **Focus:** 2px Pine Ink outline with 2px offset; sidebar links use Aged Brass; never remove it.

### Inputs / Fields
- **Style:** Drafting Paper field, 1px Blueprint Rule border, 2px radius, 0.35rem × 0.6rem padding, Graphite Ink text.
- **Focus:** 2px Pine Ink outline with 1px offset; the field border also darkens to Graphite Ink.
- **Textareas:** same paper field and 2px radius; placeholders stay supportive and specific.

### Panels / Functional Containers
- **Corner Style:** 2px radius.
- **Background:** Drafting Paper on Blueprint Gray-Green.
- **Border:** 1px Strong Blueprint Rule; no shadow.
- **Internal Padding:** 0.65rem × 0.85rem.
- **Use:** one panel per function (启动, 最近运行, 当前项目, 项目结构), never a page of identical floating cards.

### Navigation
- **Rail:** Graphite Ink, persistent, Streamlit native width.
- **Typography:** Segoe UI at 0.84rem; sentence-case Chinese labels; no icons.
- **Default:** Muted Sage text, 0.2rem × 0.55rem padding, 2px transparent left border.
- **Hover:** text becomes white; 2px muted sage left rule; no background wash.
- **Active:** white text and a 2px Aged Brass left rule; no background fill. This prevents adjacent hover/active bands from overlapping.

### Tabs
- 1.25rem gap, 0.35rem vertical padding, 0.84rem sans labels.
- Active tab: Pine Ink text with a 2px Pine Ink underline.
- Inactive: Faded Graphite, no fill.

### Tables
- Flat surface, 1px Strong Blueprint Rule frame, no shadow, no rounded corners.
- Header and rows use the sans body at 0.875rem; numeric and ID columns may use the mono face.
- No zebra striping; separation comes from rules.

### Status Ledger (signature)
A four-column ruled strip directly under the masthead. Each cell has a 0.5rem × 0.8rem padding, a mono label at 0.67rem, and a serif value at 1.4rem. The top and bottom rules use Strong Blueprint Rule. The pending value may use Red Pencil; all other values stay Graphite Ink.

### Workflow Strip (signature)
A four-step ruled strip for 导入 → 检索 → 审批 → 验证. The step number is 0.75rem mono Faded Graphite, the step name is 1rem serif, and the supporting line is 0.74rem sans. Red is reserved for the pending step, not the numbers. Use the strip only because this content is genuinely a sequence; do not apply the pattern to unordered feature lists.

### Approval Gate (signature)
The gate sits above diagnostics on the repair page: a hash-check status line, an optional comment field, then one pine primary action and two outlined secondary actions. It must be visible before the diff. Red Pencil appears only when the target hash is stale or the action is destructive.

### Project Explorer
Architecture positions are computed recursively from `contains` edges as a left-to-right tree; `imports` are a separate, default-off layer and never influence coordinates. Call view is organized around function-entry ExecutionFlows; a separate function-neighborhood mode is labeled as local, not a full execution flow.
The exploration surface is the product's primary workspace: a narrow left control column for view/focus/search, a wide center Plotly canvas, and a right node-detail panel. Architecture, call, and dataflow are separate views with separate legends; the graph never substitutes a guessed call for an unresolved one. Use Drafting Paper for the canvas, Pine Ink for resolved calls, muted rules for contains/imports, brass for parameters, and Red Pencil only for returns or failure states.

### Graph Node Detail
The right panel is a document card, not a dashboard: serif node name, mono path/line metadata, signature, docstring, source excerpt, then callers/callees. AI explanation is a secondary action and must be visibly marked as LLM or offline template.

### Page Links
Serif at 1.05rem, Pine Ink, no arrow glyph. Hover adds a 1px Pine Ink underline. Labels are outcome verbs — 导入仓库, 发起任务, 审批 Patch — not marketing phrases.

## Do's and Don'ts

### Do:
- **Do** keep the backdrop Blueprint Gray-Green and functional panels Drafting Paper.
- **Do** use Pine Ink for the one primary action and link color on a view.
- **Do** use 1px rules and paper-tone changes to separate regions; panel borders are Strong Blueprint Rule.
- **Do** set mastheads in the serif stack at 2.1rem/600 and section titles at 1.3rem/600.
- **Do** use the mono stack only for IDs, paths, counts, ledger labels, and machine status.
- **Do** reserve Red Pencil for pending, risk, rejection, and failure.
- **Do** put approval before the diff, and show target-file hash status before enabling approval.
- **Do** keep the sidebar Graphite Ink with a text-and-left-rule active state, never a filled pill.

### Don't:
- **Don't** add gradients, box shadows, glows, glass, or floating cards.
- **Don't** use the old SaaS blue, violet, or generic dashboard accents.
- **Don't** turn panels into rounded cards with identical padding and soft shadows.
- **Don't** use pills for status or actions; use a ruled label or a 2px-radius control.
- **Don't** use emoji, icon stickers, or arrow glyphs in navigation and action labels.
- **Don't** use all-caps tracked labels or decorative eyebrow text above headings.
- **Don't** use numbered markers unless the content is an actual sequence, as in the workflow strip.
- **Don't** place a primary action below a long explanation or below the fold; the gate belongs at the top.
- **Don't** use Red Pencil for ordinary emphasis or decoration.
