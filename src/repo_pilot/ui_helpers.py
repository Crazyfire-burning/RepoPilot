'Streamlit 界面共享工具（不含业务流程）。'
from __future__ import annotations
_P='duration_ms'
_O='source'
_N='_flash'
_M='passed'
_L='failed'
_K='rejected'
_J='applied'
_I='approval'
_H='manager'
_G='status'
_F='selected_project_id'
_E=False
_D='project'
_C='project_id'
_B=True
_A=None
import html as html_lib
import json,shutil,sys
from datetime import datetime
from pathlib import Path
from typing import Any
import streamlit as st
import streamlit.components.v1 as components
ROOT=Path(__file__).resolve().parents[2]
SRC=Path(__file__).resolve().parents[1]
if str(SRC)not in sys.path:sys.path.insert(0,str(SRC))
from repo_pilot.config import get_settings
from repo_pilot.language.registry import display_name
from repo_pilot.services.approval_service import ApprovalService
from repo_pilot.services.project_service import ProjectService
from repo_pilot.services.report_service import ReportService
from repo_pilot.services.graph_service import GraphService
from repo_pilot.services.graph_explain_service import GraphExplainService
from repo_pilot.services.explanation_service import ExplanationService
from repo_pilot.services.pipeline_service import AnalysisPipelineService
from repo_pilot.services.project_chat_service import ProjectChatService
from repo_pilot.services.task_service import TaskService
from repo_pilot.workspace.manager import WorkspaceManager
SERIF='"Iowan Old Style", "Palatino Linotype", "Book Antiqua", "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", Georgia, serif'
BODY='"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'
MONO='"Cascadia Mono", "Cascadia Code", Consolas, monospace'
@st.cache_resource(show_spinner=_E)
def _build_services(workspace_root:str)->dict[str,Any]:
	settings=get_settings();manager=WorkspaceManager(settings);project=ProjectService(settings,manager);graph=GraphService(settings,manager);report=ReportService(settings,manager);explanation=ExplanationService(settings,manager=manager,graph_service=graph);approval=ApprovalService(settings,manager);return{'settings':settings,_H:manager,_D:project,'task':TaskService(settings,manager,report_service=report,approval_service=approval),_I:approval,'report':report,'graph':graph,'graph_explain':GraphExplainService(settings),'explanation':explanation,'pipeline':AnalysisPipelineService(settings,manager=manager,project_service=project,graph_service=graph,explanation_service=explanation,report_service=report),'chat':ProjectChatService(settings,manager=manager,project_service=project,graph_service=graph,explanation_service=explanation)}
def get_services()->dict[str,Any]:return _build_services(str(get_settings().workspace_root))
def inject_css()->_A:st.markdown(f'''
        <style>
        :root {{
            --paper: #ECEFE7;
            --panel: #F6F7F1;
            --ink: #1B211D;
            --muted: #5D675F;
            --rule: #C6CDC1;
            --rule-strong: #AEB8A9;
            --field-rule: #5D675F;
            --forest: #1E4D3B;
            --forest-deep: #163B2D;
            --forest-soft: #DCE7DA;
            --forest-soft-hover: #CFDDCB;
            --rust: #B2492F;
            --brass: #C9A45C;
            --sidebar-text: #C6D0C4;
            --rp-select-radius: 10px;
            --rp-dialog-radius: 14px;
        }}
        html {{ font-size: 16px; }}
        body, .stApp {{ background: var(--paper); color: var(--ink); font-family: {BODY}; font-size: 14px; line-height: 1.55; }}
        [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: var(--paper); padding-top: 0 !important; }}
        [data-testid="stHeader"], [data-testid="stSidebarCollapseButton"] {{ display: none !important; }}
        [data-testid="stToolbar"], #MainMenu, [data-testid="stDecoration"], [data-testid="stSidebarNav"] {{ visibility: hidden; display: none; }}
        .block-container {{ max-width: 1500px; padding: .05rem 1.3rem 1rem 1.3rem !important; }}
        [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], .stButton button, input, textarea {{ font-family: {BODY}; font-size: 14px; line-height: 1.55; }}
        h1, h2, h3, h4, .mast-title, .ledger strong, .project-strip b, .flow b {{
            font-family: {SERIF}; font-weight: 600; letter-spacing: -.015em; color: var(--ink);
        }}
        h1 span, h2 span, h3 span, h4 span, [data-testid="stHeadingWithActionElements"], [data-testid="stHeadingWithActionElements"] * {{ font-family: {SERIF} !important; }}
        h1 {{ font-size: 1.9rem !important; }}
        h2 {{ font-size: 1.3rem !important; margin: .9rem 0 .3rem !important; }}
        h3 {{ font-size: 1.1rem !important; margin: .7rem 0 .2rem !important; }}
        h4 {{ font-size: .98rem !important; }}
        p {{ max-width: 76ch; }}
        a {{ color: var(--forest); }}
        .sr-only {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }}
        .mast {{ border-bottom: 1px solid var(--rule); padding: 0 0 .32rem; margin: -.15rem 0 .55rem; }}
        [data-testid="stMarkdownContainer"]:has(> .mast), div:has(> .mast) {{ margin-bottom: 0 !important; }}
        .mast-title {{ font-size: 1.45rem; line-height: 1.05; letter-spacing: -.01em; }}
        .mast p {{ margin: .08rem 0 0; color: var(--muted); font-size: .78rem; max-width: 78ch; display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }}
        .mast p:empty {{ display: none; }}
        .ledger {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--rule-strong); border-bottom: 1px solid var(--rule-strong); margin: .25rem 0 1rem; }}
        .ledger > div {{ padding: .5rem .8rem; border-right: 1px solid var(--rule-strong); }}
        .ledger > div:last-child {{ border-right: 0; }}
        .ledger span, .project-strip span {{ display: block; font-family: {MONO}; font-size: .75rem; color: var(--muted); margin-bottom: .05rem; }}
        .ledger strong {{ font-size: 1.4rem; display: block; }}
        .ledger .ledger-text {{ font-size: 1.05rem; padding-top: .18rem; }}
        .ledger .attention, .side-pending b {{ color: var(--rust); }}
        .hair {{ border-top: 1px solid var(--rule-strong); margin: .55rem 0; }}
        [data-testid="stVerticalBlock"] {{ gap: .22rem !important; }}
        [data-testid="stElementContainer"] {{ margin-bottom: .1rem !important; }}
        [data-testid="stCaptionContainer"] {{ margin: .05rem 0 !important; }}
        .flow {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--rule-strong); border-bottom: 1px solid var(--rule-strong); margin: .8rem 0 .3rem; }}
        .flow > div {{ padding: .55rem .8rem; border-right: 1px solid var(--rule-strong); }}
        .flow > div:last-child {{ border-right: 0; }}
        .flow span {{ font-family: {MONO}; font-size: .75rem; color: var(--muted); }}
        .flow b {{ display: block; font-size: 1rem; margin: .05rem 0; }}
        .flow p {{ margin: 0; color: var(--muted); font-size: .74rem; }}
        .project-strip {{ display: grid; grid-template-columns: 1.2fr .6fr .6fr 1fr; border-top: 1px solid var(--rule-strong); border-bottom: 1px solid var(--rule-strong); }}
        .project-strip > div {{ padding: .4rem .7rem; border-right: 1px solid var(--rule-strong); }}
        .project-strip > div:last-child {{ border-right: 0; }}
        .project-strip b {{ display: block; font-size: 1rem; }}
        .pending-note {{ color: var(--rust); font-size: .82rem; margin-top: .55rem; }}
        .side-pending {{ color: var(--sidebar-text); font-family: {MONO}; font-size: .75rem; margin: .45rem 0 .1rem; }}
        .brand {{ font-family: {SERIF}; font-size: 1.55rem; font-weight: 600; color: #F2F4EC; letter-spacing: -.02em; line-height: 1.1; }}
        .brand-sub {{ color: #8E9A8D; font-size: .72rem; margin: .2rem 0 1rem; }}
        .side-rule {{ border-top: 1px solid #354039; margin: .7rem 0; }}
        .side-note {{ color: #8E9A8D; font-size: .72rem; line-height: 1.35; overflow-wrap: anywhere; }}
        .side-note b {{ color: #CDD6C9; font-weight: 600; }}
        [data-testid="stSidebarContent"] {{ display: flex !important; flex-direction: column; }}
        [data-testid="stSidebarContent"] > div:last-child {{ flex: 1 1 auto; display: flex; flex-direction: column; min-height: 0; padding-bottom: 1.2rem !important; }}
        [data-testid="stSidebarContent"] > div:last-child > div {{ flex: 1 1 auto; display: flex; flex-direction: column; min-height: 0; }}
        [data-testid="stSidebarContent"] .stVerticalBlock:has(.rp-side-head) {{ flex: 1 1 auto; min-height: 0; }}
        [data-testid="stSidebarContent"] .stVerticalBlock:has(.rp-side-head) > [data-testid="stElementContainer"]:has(.side-rule) {{ margin-top: auto; }}
        [data-testid="stSidebar"] {{ background: var(--ink); }}
        body:has(.sidebar-collapsed) [data-testid="stSidebar"] {{ display: none !important; }}
        body:has(.sidebar-collapsed) [data-testid="stMain"] {{ margin-left: 0 !important; width: 100% !important; }}
        body:has(.sidebar-collapsed) [data-testid="stAppViewContainer"] {{ grid-template-columns: 0 1fr !important; }}
        body:has(.sidebar-collapsed) [class*="st-key-sidebar_expand"] {{ position: fixed !important; top: .3rem !important; left: .35rem !important; z-index: 10001 !important; width: auto !important; }}
        body:has(.sidebar-collapsed) [class*="st-key-sidebar_expand"] button {{ background: var(--panel) !important; color: var(--ink) !important; border: 1px solid var(--rule-strong) !important; border-radius: 2px !important; padding: .22rem .55rem !important; font-family: "Segoe UI Variable", "Segoe UI", system-ui, sans-serif !important; font-size: .78rem !important; box-shadow: none !important; }}
        body:has(.sidebar-collapsed) .block-container {{ padding-left: 2.9rem !important; }}
        [data-testid="stSidebar"] a {{ color: var(--sidebar-text) !important; text-decoration: none; display: block; padding: .2rem .55rem; border-left: 2px solid transparent; font-family: {BODY} !important; font-size: .84rem !important; }}
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {{ justify-content: center; padding: .35rem .55rem !important; }}
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] > span:last-child {{ display: none !important; }}
        [data-testid="stSidebar"] a span[data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded", "Material Icons", sans-serif !important; font-size: 1.28rem !important; line-height: 1 !important; color: inherit !important; font-weight: 400 !important; }}
        .rp-icon-toggle {{ display: inline-flex; width: 2.15rem; height: 2.15rem; align-items: center; justify-content: center; padding: 0; border: 0; border-radius: 0; background: transparent; color: var(--sidebar-text); cursor: pointer; }}
        .rp-icon-toggle:hover {{ color: #FFFFFF; border-color: var(--brass); }}
        .rp-icon-toggle svg {{ width: 1.18rem; height: 1.18rem; display: block; }}
        .rp-toggle-wrap {{ display: flex; justify-content: flex-end; margin: .1rem 0 .25rem; }}
        .rp-expand-fixed {{ position: fixed; top: .3rem; left: .35rem; z-index: 10001; display: none; color: var(--ink); }}
        body:has(.sidebar-collapsed) .rp-expand-fixed,
        body:has([data-testid="stSidebar"][data-collapsed="true"]) .rp-expand-fixed {{ display: inline-flex; }}
        body:has([data-testid="stSidebar"][data-collapsed="true"]) .block-container {{ padding-left: 2.9rem !important; }}
        [class*="st-key-sidebar_collapse"], [class*="st-key-sidebar_expand"] {{ display: none !important; }}
        .rp-nav {{ display: flex; flex-direction: column; align-items: flex-start; gap: .18rem; margin: .55rem 0 .7rem; }}
        .rp-nav-link {{ display: flex; width: 2.25rem; height: 2.25rem; align-items: center; justify-content: center; color: var(--sidebar-text); border-radius: 999px; text-decoration: none; border-left: 2px solid transparent; }}
        .rp-nav-link:hover {{ color: #FFFFFF; background: rgba(255,255,255,.08); }}
        .rp-nav-link.active {{ color: #FFFFFF; border-left-color: var(--brass); background: rgba(255,255,255,.06); }}
        .rp-nav-link svg {{ width: 1.2rem; height: 1.2rem; display: block; }}
        [data-testid="stSidebar"] a.rp-nav-link {{ display: flex !important; align-items: center; justify-content: flex-start; }}
        .rp-side-head {{ display: flex; align-items: flex-start; justify-content: space-between; gap: .45rem; margin: .15rem 0 .55rem; }}
        .rp-side-head .brand {{ line-height: 1.05; }}
        .rp-nav {{ width: 100%; align-items: stretch; gap: .12rem; margin: .35rem 0 .45rem; }}
        .rp-nav-link {{ width: 100%; height: auto; justify-content: flex-start; gap: .55rem; padding: .35rem .55rem; border-radius: 2px; }}
        .rp-nav-link .rp-nav-label {{ font-family: {BODY}; font-size: .86rem; line-height: 1.3; }}
        .rp-icon-toggle.rp-expand-fixed {{
            width: auto !important; height: auto !important; min-height: 2rem !important;
            display: none; align-items: center; gap: .45rem;
            padding: .25rem .7rem !important; border: 1px solid var(--rule-strong) !important;
            border-radius: 999px !important; background: var(--panel) !important; color: var(--ink) !important;
            font-family: {BODY} !important; font-size: .78rem !important; box-shadow: none !important;
        }}
        body:has(.sidebar-collapsed) .rp-icon-toggle.rp-expand-fixed,
        body:has([data-testid="stSidebar"][data-collapsed="true"]) .rp-icon-toggle.rp-expand-fixed {{ display: inline-flex !important; }}
        .rp-icon-toggle.rp-expand-fixed svg {{ width: 1.05rem; height: 1.05rem; flex: 0 0 auto; }}
        .rp-expand-name {{ max-width: 15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        .rp-side-projects-title {{ color: var(--sidebar-muted, #8E9A8D); font-size: .7rem; margin: .65rem 0 .18rem; }}
        [class*="st-key-rp-side-projects"] {{ max-height: calc(100vh - 24rem); min-height: 1.5rem; overflow-y: auto; overflow-x: hidden; padding-top: .75rem; padding-right: .15rem; scrollbar-gutter: stable; }}
        [class*="st-key-rp-side-projects"] .stButton button {{
            width: 100%; justify-content: flex-start; text-align: left;
            min-height: 2rem !important; padding: .3rem .55rem !important;
            border: 0 !important;
            border-radius: 10px !important; background: transparent !important;
            color: var(--sidebar-text) !important; font-weight: 400 !important;
            font-family: {BODY} !important; font-size: .86rem !important; box-shadow: none !important;
        }}
        [class*="st-key-rp-side-projects"] .stButton button:hover {{ background: rgba(255,255,255,.07) !important; color: #FFFFFF !important; }}
        [class*="st-key-rp-side-projects"] .stButton button p {{ max-width: none; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
        [class*="st-key-rp-side-projects"] [class*="st-key-rp-project-active-"] button {{
            background: rgba(255,255,255,.12) !important; color: #FFFFFF !important;
        }}
        [data-testid="stSidebar"] [class*="st-key-sidebar_collapse"] {{ display: flex; justify-content: flex-end; }}
        [data-testid="stSidebar"] [class*="st-key-sidebar_collapse"] button {{ width: 2.15rem !important; height: 2.15rem !important; min-height: 2.15rem !important; padding: 0 !important; font-size: 0 !important; background-color: transparent !important; background-image: url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjQzZEMEM0iBzdHJva2Utd2lkdGg9IjEuNyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSI0IiB3aWR0aD0iMTgiIGhlaWdodD0iMTYiIHJ4PSIyIi8+PHBhdGggZD0iTTkgNHYxNiIvPjxwYXRoIGQ9Ik02IDl2NiIvPjwvc3ZnPg==") !important; background-repeat: no-repeat !important; background-position: center !important; background-size: 1.18rem 1.18rem !important; border: 1px solid rgba(198,208,196,.28) !important; border-radius: 999px !important; box-shadow: none !important; }}
        body:has(.sidebar-collapsed) [class*="st-key-sidebar_expand"] button {{ width: 2.15rem !important; height: 2.15rem !important; min-height: 2.15rem !important; padding: 0 !important; font-size: 0 !important; background-color: #F6F7F1 !important; background-image: url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjMUIyMTFEIiBzdHJva2Utd2lkdGg9IjEuNyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSI0IiB3aWR0aD0iMTgiIGhlaWdodD0iMTYiIHJ4PSIyIi8+PHBhdGggZD0iTTkgNHYxNiIvPjxwYXRoIGQ9Ik02IDl2NiIvPjwvc3ZnPg==") !important; background-repeat: no-repeat !important; background-position: center !important; background-size: 1.18rem 1.18rem !important; border: 1px solid var(--rule-strong) !important; border-radius: 999px !important; box-shadow: none !important; }}
        [data-testid="stSidebar"] a span {{ font-family: {BODY} !important; font-size: .84rem !important; }}
        [data-testid="stSidebar"] a:hover {{ color: #FFFFFF !important; background: transparent !important; border-left-color: #788A79; }}
        body:has(.page-projects) [data-testid="stSidebar"] a[href$="Projects"],
        body:has(.page-workbench) [data-testid="stSidebar"] a[href$="Workbench"],
        body:has(.page-approval) [data-testid="stSidebar"] a[href$="Approval"],
        body:has(.page-reports) [data-testid="stSidebar"] a[href$="Reports"] {{
            color: #FFFFFF !important; border-left-color: var(--brass) !important; background: transparent !important;
        }}
        [class*="st-key-rp-panel"] {{ background: var(--panel) !important; border: 1px solid var(--rule-strong) !important; border-radius: 2px !important; padding: .65rem .85rem !important; }}
        [data-testid="stForm"] {{ border: 1px solid var(--rule-strong); border-radius: 2px; padding: .8rem 1rem; background: var(--panel); }}
        .stButton button, button[kind] {{ border-radius: 2px !important; border: 1px solid var(--ink) !important; font-weight: 600; font-size: .82rem; min-height: 2rem; box-shadow: none !important; }}
        .stButton button[kind="primary"] {{ background: var(--forest) !important; border-color: var(--forest) !important; color: #F4F6EF !important; }}
        .stButton button[kind="primary"]:hover {{ background: var(--forest-deep) !important; border-color: var(--forest-deep) !important; }}
        .stButton button:hover {{ border-color: var(--forest) !important; color: var(--forest) !important; }}
        .stButton button[kind="primary"]:hover {{ color: #FFFFFF !important; }}
        [data-testid="stPopoverButton"] button, button[data-testid="stPopoverButton"] {{ background: transparent !important; border: 1px solid var(--ink) !important; color: var(--ink) !important; border-radius: 2px !important; min-height: 2rem; font-size: .82rem; }}
        [data-testid="stPopoverButton"] button:hover {{ border-color: var(--forest) !important; color: var(--forest) !important; }}
        [data-baseweb="input"], [data-baseweb="textarea"] {{ border: 1px solid var(--field-rule) !important; border-radius: 2px !important; background: var(--panel) !important; }}
        [data-baseweb="select"] > div {{ border: 1px solid var(--field-rule) !important; border-radius: 2px !important; background: var(--panel) !important; }}
        [data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] input {{ border: 0 !important; background: transparent !important; color: var(--ink) !important; }}
        [data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within {{ outline: 2px solid var(--forest); outline-offset: 1px; }}
        input:focus-visible, textarea:focus-visible, button:focus-visible, a:focus-visible, [role="tab"]:focus-visible {{ outline: 2px solid var(--forest) !important; outline-offset: 2px !important; }}
        [data-testid="stSidebar"] a:focus-visible {{ outline-color: var(--brass) !important; }}
        [data-testid="stPageLink"] a, [data-testid="stPageLink"] a span, a[data-testid="stPageLink-NavLink"], a[data-testid="stPageLink-NavLink"] span {{ font-family: {SERIF} !important; font-size: 1.05rem !important; color: var(--forest) !important; text-decoration: none; }}
        [data-testid="stPageLink"] a {{ border-bottom: 1px solid transparent; padding-bottom: 1px; }}
        [data-testid="stPageLink"] a:hover {{ border-bottom-color: var(--forest); }}
        [data-testid="stTabs"] [role="tablist"] {{ gap: 1.25rem; }}
        [data-testid="stTabs"] button[role="tab"] {{ font-size: .84rem; border-radius: 0; padding: .35rem 0; color: var(--muted); }}
        [data-testid="stTabs"] button[aria-selected="true"] {{ color: var(--forest) !important; border-bottom: 2px solid var(--forest) !important; }}
        [data-testid="stDataFrame"] {{ border: 1px solid var(--rule-strong) !important; border-radius: 2px !important; }}
        [data-testid="stDataFrame"] [role="columnheader"] {{ background: var(--panel) !important; font-family: {MONO} !important; font-size: .7rem !important; }}
        [data-testid="stCode"], [data-testid="stCode"] pre, pre {{ border-radius: 2px !important; border: 1px solid var(--rule-strong) !important; background: var(--panel) !important; }}
        code {{ background: #E2E7DD !important; color: var(--ink) !important; border-radius: 2px; font-family: {MONO}; font-size: .82rem; }}
        [data-testid="stAlert"] {{ background: var(--panel) !important; border: 1px solid var(--rule-strong) !important; border-radius: 2px !important; color: var(--ink) !important; }}
        [data-testid="stAlert"] svg {{ display: none; }}
        [data-testid="stExpander"] {{ border: 1px solid var(--rule); border-radius: 2px; }}
        hr {{ margin: .7rem 0 !important; border: 0 !important; border-top: 1px solid var(--rule-strong) !important; }}
        ::selection {{ background: #C9D5C2; color: var(--ink); }}
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"],
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span {{
            font-family: {BODY}!important; font-size: .84rem !important; color: var(--sidebar-text) !important;
            border-radius: 0 !important; padding: .2rem .55rem !important;
        }}
        [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {{
            color: #FFFFFF !important; border-left-color: #788A79 !important; background: transparent !important;
        }}
        body:has(.page-projects) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Projects"],
        body:has(.page-workbench) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Workbench"],
        body:has(.page-approval) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Approval"],
        body:has(.page-reports) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Reports"] {{
            color: #FFFFFF !important; border-left-color: var(--brass) !important; background: transparent !important;
        }}
        body:has(.page-projects) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Projects"] span,
        body:has(.page-workbench) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Workbench"] span,
        body:has(.page-approval) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Approval"] span,
        body:has(.page-reports) [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][href$="Reports"] span {{
            color: #FFFFFF !important;
        }}
        [class*="st-key-confirm_delete"] button {{ background: var(--rust) !important; border-color: var(--rust) !important; color: #FFF7F1 !important; }}
        [data-testid="stAlertContainer"], [data-testid^="stAlertContent"] {{
            background: var(--panel) !important; color: var(--ink) !important;
        }}
        [data-testid="stAlertContainer"] {{ border: 0 !important; }}
        [data-testid="stSelectbox"] .react-aria-ComboBox > div,
        [data-testid="stMultiSelect"] .react-aria-ComboBox > div,
        [data-testid="stNumberInput"] .react-aria-NumberField > div {{
            border: 1px solid var(--field-rule) !important; border-radius: 999px !important; background: var(--panel) !important; padding-left: .9rem !important; padding-right: .9rem !important;
        }}
        [data-testid="stSelectbox"] [role="listbox"], [data-testid="stMultiSelect"] [role="listbox"] {{ border-radius: 12px !important; overflow: hidden !important; }}
        [class*="st-key-graph_search"] .react-aria-TextField > div {{ border-radius: 999px !important; padding-left: .9rem !important; padding-right: .9rem !important; }}
        [class*="st-key-graph_search"] [data-baseweb="input"],
        [class*="st-key-graph_search"] div:has(> input),
        [class*="st-key-graph_search"] input {{ border-radius: 999px !important; padding-left: .9rem !important; padding-right: .9rem !important; }}
        [data-testid="stTextInput"] div:has(> input),
        [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stTextInput"] input {{
            border-radius: 999px !important; padding-left: .9rem !important; padding-right: .9rem !important;
        }}
        [data-testid="stTextArea"] div:has(> textarea), [data-testid="stTextArea"] textarea {{
            border-radius: 10px !important;
        }}
        [data-testid="stTextInput"] div:has(> input), [data-testid="stTextArea"] div:has(> textarea) {{
            border: 1px solid var(--field-rule) !important; background: var(--panel) !important;
        }}
        .rp-import-source-title {{ color: var(--muted); font-family: {MONO}; font-size: .7rem; line-height: 1.25; margin: .05rem 0 .35rem; }}
        [data-testid="stMarkdownContainer"]:has(> .rp-import-source-title) {{ margin-bottom: 0 !important; }}
        [class*="st-key-rp-import-source"] {{ background: var(--panel) !important; border: 1px solid var(--rule-strong) !important; border-radius: var(--rp-select-radius, 10px) !important; padding: .55rem .75rem !important; }}
        [class*="st-key-rp-import-source"] [data-testid="stFileUploader"] {{ margin: 0 !important; }}
        [class*="st-key-rp-import-source"] [data-testid="stFileUploaderDropzone"] {{ border: 0 !important; border-radius: 0 !important; background: transparent !important; padding: .05rem 0 !important; }}
        [class*="st-key-rp-import-source"] [data-testid="stFileUploaderDropzone"] button p {{ font-size: 0 !important; }}
        [class*="st-key-rp-import-source"] [data-testid="stFileUploaderDropzone"] button p::after {{ content: "选择文件夹"; font-size: .82rem; font-weight: 600; }}
        [class*="st-key-rp-import-source"] [data-testid="stFileUploaderDropzoneInstructions"] {{ display: none !important; }}
        [data-testid="stDialog"] section[role="dialog"] [data-testid="stFileUploaderDropzone"] button {{ min-width: 10rem !important; width: auto !important; justify-content: flex-start !important; text-align: left !important; padding-left: .55rem !important; padding-right: .55rem !important; white-space: nowrap; border-radius: var(--rp-select-radius, 10px) !important; }}
        [data-testid="stDialog"] section[role="dialog"] [data-testid="stFileUploaderDropzone"] button > div {{ justify-content: flex-start !important; }}
        [class*="st-key-rp-import-cancel"] button,
        [class*="st-key-rp-import-start"] button,
        [class*="st-key-rp-file-picker-confirm"] button {{ border-radius: var(--rp-select-radius, 10px) !important; }}
        [class*="st-key-rp-import-start"] button[kind="primary"] {{ background: var(--forest-soft) !important; border-color: var(--forest, #1E4D3B) !important; color: var(--forest-deep, #163B2D) !important; }}
        [class*="st-key-rp-import-start"] button[kind="primary"]:hover {{ background: var(--forest-soft-hover) !important; border-color: var(--forest-deep, #163B2D) !important; color: var(--forest-deep, #163B2D) !important; }}
        [class*="st-key-rp-import-start"] button:disabled {{ background: var(--panel) !important; border-color: var(--rule, #C6CDC1) !important; color: var(--muted, #5D675F) !important; }}
        [data-testid="stDialog"] section[role="dialog"] [data-testid="stExpander"] {{ border-radius: var(--rp-select-radius, 10px) !important; }}
        [data-testid="stDialog"] section[role="dialog"] [data-testid="stFileUploaderFile"] {{ border-radius: var(--rp-select-radius, 10px) !important; }}
        [data-testid="stDialog"] section[role="dialog"] {{ background: var(--panel) !important; border: 1px solid var(--ink) !important; border-radius: var(--rp-dialog-radius, 14px) !important; box-shadow: 0 16px 40px rgba(27,33,29,.24) !important; }}
        [data-testid="stDialog"] section[role="dialog"] h2 {{ margin: 0 !important; padding: .7rem 1.35rem .1rem !important; height: auto !important; }}
        [data-testid="stDialog"] section[role="dialog"] > h2 + div {{ padding-top: .15rem !important; }}
        [class*="st-key-open_import_dialog"] {{ display: none !important; }}
                @media (max-width: 900px) {{
            .block-container {{ padding: .45rem .9rem 2rem; }}
            .ledger, .flow {{ grid-template-columns: repeat(2, 1fr); }}
            .project-strip {{ grid-template-columns: repeat(2, 1fr); }}
            .mast-title {{ font-size: 1.7rem; }}
        }}
        </style>
        ''',unsafe_allow_html=_B)
_PANEL_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/><path d="M6 9v6"/></svg>'
_SIDEBAR_JS = """
<script>
(function(){
  const doc = window.parent.document;
  const win = window.parent;
  let observedSidebar = null;
  let observedPanel = null;
  const resizeObserver = new ResizeObserver(updateCenter);

  function updateCenter(){
    const sidebar = doc.querySelector('[data-testid="stSidebar"]');
    const sideWidth = sidebar ? Math.max(0, sidebar.getBoundingClientRect().width) : 0;
    const panel = doc.querySelector('[class*="st-key-node-detail-panel"], [class*="st-key-repair-file-panel"]');
    const rightWidth = panel ? Math.max(0, panel.getBoundingClientRect().width) : 0;
    const viewportWidth = doc.documentElement.clientWidth || win.innerWidth;
    const centerWidth = Math.max(0, viewportWidth - sideWidth - rightWidth);
    doc.documentElement.style.setProperty('--rp-center-x', (sideWidth + centerWidth / 2) + 'px');
    doc.documentElement.style.setProperty('--rp-center-width', centerWidth + 'px');
  }

  function observeTargets(){
    const sidebar = doc.querySelector('[data-testid="stSidebar"]');
    if(sidebar !== observedSidebar){
      if(observedSidebar) resizeObserver.unobserve(observedSidebar);
      observedSidebar = sidebar;
      if(observedSidebar) resizeObserver.observe(observedSidebar);
    }
    const panel = doc.querySelector('[class*="st-key-node-detail-panel"], [class*="st-key-repair-file-panel"]');
    if(panel !== observedPanel){
      if(observedPanel) resizeObserver.unobserve(observedPanel);
      observedPanel = panel;
      if(observedPanel) resizeObserver.observe(observedPanel);
    }
  }

  function bind(){
    doc.querySelectorAll('.rp-icon-toggle, .rp-nav-import').forEach(function(btn){
      if(btn.dataset.rpBound === '1') return;
      btn.dataset.rpBound = '1';
      btn.addEventListener('click', function(ev){
        const target = btn.dataset.target;
        if(target === 'sidebar_collapse'){
          const native = doc.querySelector('[data-testid="stSidebarCollapseButton"] button');
          if(native){ native.click(); return; }
        }
        if(target === 'sidebar_expand'){
          const native = doc.querySelector('[data-testid="stExpandSidebarButton"]');
          if(native){ native.click(); return; }
        }
        const hidden = doc.querySelector('[class*="st-key-' + target + '"] button');
        if(hidden){
          if(btn.classList.contains('rp-nav-import')) ev.preventDefault();
          hidden.click();
        }
      });
    });
    observeTargets();
    updateCenter();
  }
  bind();
  win.addEventListener('resize', updateCenter);
  new MutationObserver(bind).observe(doc.body, {childList:true, subtree:true, attributes:true, attributeFilter:['style','class','data-collapsed']});
})();
</script>
"""

def _sidebar_links(active:str)->str:
	items=[
		('explorer','/Project_Explorer','探索','<circle cx="6" cy="5" r="2"/><circle cx="18" cy="12" r="2"/><circle cx="6" cy="19" r="2"/><path d="M8 5h4a2 2 0 0 1 2 2v3M8 19h4a2 2 0 0 0 2-2v-3M12 12h4"/>'),
		('repair','/Repair','修复','<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M9 5V3h6v2"/><path d="M8.5 13.5l2.2 2.2 4.3-4.3"/>'),
		('projects','/Projects','项目导入','<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2h8.5A1.5 1.5 0 0 1 21 8.5v9A1.5 1.5 0 0 1 19.5 19h-15A1.5 1.5 0 0 1 3 17.5z"/>'),
	]
	if active in {'workbench','approval','reports'}:
		active='repair'
	links=[]
	for key,href,label,path in items:
		cls='rp-nav-link active'if key==active else'rp-nav-link'
		action=''
		if key=='projects':
			cls+=' rp-nav-import';action=' data-target="open_import_dialog"'
		links.append(f'<a class="{cls}" href="{href}" title="{label}" aria-label="{label}"{action}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg><span class="rp-nav-label">{label}</span></a>')
	return '<nav class="rp-nav" aria-label="主导航">' + ''.join(links) + '</nav>'

def _request_import_dialog()->_A:
	st.session_state['_rp_import_dialog_open']=True
	st.session_state.pop('_rp_file_picker_open',_B)
	st.session_state.pop('_rp_file_picker_pending',_B)

def sidebar_nav(active:str='explorer')->_A:
	settings=get_settings();services=get_services();pending=services['task'].list_pending_approvals();projects=services['project'].list_projects();project_id=st.session_state.get('selected_project_id')
	if not project_id or not any(item.get('project_id')==project_id for item in projects):project_id=projects[0]['project_id']if projects else''
	project=next((item for item in projects if item.get('project_id')==project_id),None)or{}
	project_name=project.get('name')or'RepoPilot'
	st.markdown(f'<button class="rp-icon-toggle rp-expand-fixed" data-target="sidebar_expand" title="展开导航 · {html_lib.escape(str(project_name))}" aria-label="展开导航"><span>{_PANEL_ICON}</span><span class="rp-expand-name">{html_lib.escape(str(project_name))}</span></button>',unsafe_allow_html=_B)
	with st.sidebar:
		st.markdown(f'<div class="rp-side-head"><div class="brand">RepoPilot</div><button class="rp-icon-toggle" data-target="sidebar_collapse" title="收起导航" aria-label="收起导航">{_PANEL_ICON}</button></div>',unsafe_allow_html=_B)
		st.markdown(_sidebar_links(active),unsafe_allow_html=_B)
		st.markdown('<div class="rp-side-projects-title">项目记录</div>',unsafe_allow_html=_B)
		with st.container(key='rp-side-projects'):
			if not projects:st.caption('暂无项目')
			for item in projects:
				item_id=str(item.get('project_id')or'');is_active=item_id==project_id
				key=f"rp-project-active-{item_id}"if is_active else f"rp-project-{item_id}"
				if st.button(escape_md(item.get('name')or item_id),key=key,use_container_width=_B,type='secondary'):
					st.session_state['selected_project_id']=item_id
					st.rerun()
		if pending:st.markdown(f'<div class="side-pending">待审批 <b>{len(pending)}</b></div>',unsafe_allow_html=_B)
		st.markdown('<div class="side-rule"></div>',unsafe_allow_html=_B);mode='LLM'if settings.llm_enabled else'离线确定性';root=str(settings.workspace_root);short='workspace/';st.markdown(f'<div class="side-note">运行模式<br><b>{mode}</b></div><div class="side-note" style="margin-top:.2rem" title="{root}">数据目录<br>{short}</div>',unsafe_allow_html=_B)
		st.button('打开项目导入',key='open_import_dialog',on_click=_request_import_dialog)
	st.markdown('<div class="sidebar-expanded"></div>',unsafe_allow_html=_B)
	components.html(_SIDEBAR_JS,height=0)
	st.markdown(f'<div class="page-{active}" aria-hidden="true"></div>',unsafe_allow_html=_B)
	if st.session_state.get('_rp_import_dialog_open'):
		from repo_pilot.import_dialog import show_import_dialog
		show_import_dialog(services)
def page_link(page:str,label:str,icon:str|_A=_A)->_A:
	'多页导航链接；侧栏使用 Material 图标，文字仅作为可访问名称。'
	if icon:
		try:
			st.page_link(page,label=label,icon=f':material/{icon}:',help=label)
			return
		except Exception:
			pass
	try:st.page_link(page,label=label)
	except Exception:st.markdown(f"**{label}**")
def hero(title:str,subtitle:str,badges:list[str]|_A=_A)->_A:st.markdown(f'<h1 class="sr-only">{title}</h1><div class="mast"><div class="mast-title" aria-hidden="true">{title}</div><p>{subtitle}</p></div>',unsafe_allow_html=_B)
def project_selector(*,key:str='project_select',sidebar:bool=_B,label:str='当前项目')->str|_A:
	services=get_services();projects=services[_D].list_projects()
	if not projects:st.info('还没有项目，请先在「项目管理」导入一个仓库。');return
	labels={f"{item["name"]} · {item[_C]}":item[_C]for item in projects};current=selected_project_id();options=list(labels);default_index=next((index for(index,item)in enumerate(projects)if item[_C]==current),0);container=st.sidebar if sidebar else st;choice=container.selectbox(label,options,index=default_index,key=f"{key}:{current}");project_id=labels[choice];st.session_state[_F]=project_id;return project_id
def selected_project_id()->str|_A:
	services=get_services();projects=services[_D].list_projects()
	if not projects:return
	current=st.session_state.get(_F)
	if current and any(item[_C]==current for item in projects):return current
	return projects[0][_C]
def format_bytes(size:int)->str:
	value=float(size or 0)
	for unit in('B','KB','MB','GB'):
		if value<1024 or unit=='GB':return f"{value:.1f} {unit}"if unit!='B'else f"{int(value)} B"
		value/=1024
	return f"{value:.1f} GB"
def format_time(value:str|_A)->str:
	if not value:return'—'
	try:
		parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
		if parsed.tzinfo is not _A:parsed=parsed.astimezone()
		return parsed.strftime('%Y-%m-%d %H:%M')
	except ValueError:return value[:19].replace('T',' ')
def language_text(languages:dict[str,int])->str:
	if not languages:return'未识别'
	merged:dict[str,int]={}
	for(language,count)in languages.items():name=display_name(language);merged[name]=merged.get(name,0)+count
	return'、'.join(f"{name} ×{count}"for(name,count)in sorted(merged.items(),key=lambda item:-item[1]))
STATUS_LABELS={'created':'已创建','running':'运行中','awaiting_approval':'等待审批',_J:'已应用','validated':'验证通过',_K:'已拒绝',_L:'失败','completed':'已完成','cancelled':'已取消'}
APPROVAL_LABELS={'pending':'待审批','approved':'已批准',_K:'已拒绝','revision_requested':'要求修改',_J:'已应用','stale':'已过期'}
VALIDATION_LABELS={_M:'通过',_L:'失败','error':'错误','skipped':'跳过'}
def status_label(status:str|_A)->str:return STATUS_LABELS.get(status or'',status or'—')
def approval_status_label(status:str|_A)->str:return APPROVAL_LABELS.get(status or'',status or'—')
def validation_status_label(status:str|_A)->str:return VALIDATION_LABELS.get(status or'',status or'—')
def flash(message:str,kind:str='success')->_A:st.session_state.setdefault(_N,[]).append((kind,message))
def render_flash()->_A:
	for(kind,message)in st.session_state.pop(_N,[]):getattr(st,kind,st.info)(message)
def error_block(exc:Exception|str,context:str='操作未完成')->_A:
	raw=str(exc);message=raw
	if isinstance(exc,PermissionError):message='没有权限访问该路径，请检查目录权限或改用可写目录。'
	elif'not found'in raw.lower()or'不存在'in raw or'NotFound'in raw:message='目标不存在，可能已被移动或删除。'
	elif'sha'in raw.lower()or'hash'in raw.lower():message='文件内容已变化，操作被安全拒绝。'
	st.error(f"{context}：{message}")
	with st.expander('技术详情',expanded=_E):st.code(raw,language='text')
def render_evidence(evidence:list[dict[str,Any]],*,limit:int=30)->_A:
	B='end_line';A='start_line'
	if not evidence:st.caption('暂无证据记录。');return
	rows=[]
	for item in evidence[:limit]:
		location=item.get('path','')
		if item.get(A):
			location+=f":{item[A]}"
			if item.get(B)and item[B]!=item[A]:location+=f"-{item[B]}"
		rows.append({'ID':item.get('evidence_id'),'类型':item.get('kind'),'位置':location,'说明':item.get('description'),'来源':item.get(_O,'local'),'片段':(item.get('snippet')or'').replace('\n',' ')[:160]})
	st.dataframe(rows,use_container_width=_B,hide_index=_B)
def render_tool_trace(trace:list[dict[str,Any]],*,limit:int=40)->_A:
	if not trace:st.caption('暂无工具调用记录。');return
	rows=[]
	for item in trace[:limit]:rows.append({'工具':item.get('tool'),'来源':item.get(_O,'local'),'结果':'成功'if item.get('ok')else'失败','参数':json.dumps(item.get('args')or{},ensure_ascii=_E)[:120]})
	st.dataframe(rows,use_container_width=_B,hide_index=_B)
def render_validation_strip(validation:dict[str,Any]|_A)->_A:
	A='summary'
	if not validation:st.caption('尚未生成验证报告。');return
	checks=validation.get('checks')or[];commands=validation.get('commands')or[];passed=sum(1 for check in checks if(check.get(_G)or check.get('ok'))in{_M,_B});duration=sum(int(command.get(_P)or 0)for command in commands);cols=st.columns(3);cols[0].metric('验证结果',validation_status_label(validation.get(_G)));cols[1].metric('检查项',f"{passed}/{len(checks)}"if checks else'—');cols[2].metric('耗时',f"{duration/1000:.1f}s"if duration else'—')
	if validation.get(A):st.caption(validation[A])
def rollback_application(project_id:str,run_id:str)->int:
	'Restore files changed by an applied patch from the run backup.';services=get_services();application=services[_I].get_application(project_id,run_id)
	if application is _A:raise RuntimeError('找不到该次 Patch 的应用记录')
	backup_dir=Path(application.backup_dir);working=services[_H].working_access(project_id);restored=0
	for rel in application.files:
		backup=backup_dir/rel
		if backup.exists():working.write_text(rel,backup.read_text(encoding='utf-8'));restored+=1
	services[_D].reindex(project_id);return restored
def show_error(message:str|_A)->_A:
	if message:st.error(message)
def escape_md(value:Any)->str:
	text=str(value or'')
	for character in('\\','`','*','_','[',']'):
		text=text.replace(character,'\\'+character)
	return text
def friendly_checks(checks:list[dict[str,Any]])->list[dict[str,Any]]:labels={'name':'检查项','kind':'类型',_G:'状态','ok':'结果','detail':'说明','message':'说明','severity':'严重程度','confidence':'置信度',_P:'耗时(ms)'};return[{labels.get(key,key):value for(key,value)in check.items()}for check in checks]
def lexer_for(language:str)->str:J='markdown';I='yaml';H='toml';G='json';F='cpp';E='tsx';D='typescript';C='javascript';B='java';A='python';mapping={A:A,B:B,C:C,D:D,E:E,'c':'c',F:F,G:G,H:H,I:I,J:J};return mapping.get(language or'','text')
