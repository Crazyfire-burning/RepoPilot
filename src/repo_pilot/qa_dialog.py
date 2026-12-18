"""CodeAgent project-chat dock."""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from repo_pilot.ui_helpers import error_block

_DOCK_CSS = """
<style>
[class~="st-key-rp-qa-dock"] {
    position: fixed !important;
    left: var(--rp-center-x, 50vw) !important;
    bottom: .9rem !important;
    transform: translateX(-50%) !important;
    width: min(820px, calc(var(--rp-center-width, 100vw) - 32px)) !important;
    z-index: 980 !important;
    background: var(--panel, #F6F7F1) !important;
    color: var(--ink, #1B211D);
    border: 1px solid var(--rule-strong, #AEB8A9);
    border-radius: 14px;
    box-shadow: 0 12px 40px rgba(27,33,29,.22);
    padding: .65rem .9rem .8rem !important;
    overflow: hidden;
}
body:has([class~="st-key-rp-qa-dock"]) [class*="st-key-open_qa"] { display: none !important; }
[class~="st-key-rp-qa-dock"] .rp-qa-title {
    font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif;
    font-size: 1.08rem; font-weight: 600; line-height: 1.25; margin: 0;
}
[class~="st-key-rp-qa-dock"] [class~="st-key-rp-qa-dock-head"] { margin-bottom: .1rem; }
[class~="st-key-rp-qa-dock"] [class*="st-key-rp_qa_close_"] button {
    width: 1.9rem !important; height: 1.9rem !important; min-height: 1.9rem !important;
    padding: 0 !important; border-radius: 999px !important;
    border: 1px solid var(--rule-strong, #AEB8A9) !important;
    background: var(--panel, #F6F7F1) !important; color: var(--ink, #1B211D) !important;
}
[class~="st-key-rp-qa-dock"] [class*="st-key-rp_qa_close_"] button p { display: none !important; }
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessage"] {
    background: transparent !important;
    padding: .18rem .12rem !important;
}
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageContent"] p { margin: .12rem 0; line-height: 1.42; }
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageContent"] { min-width: 0; }
[class~="st-key-rp-qa-dock"] .rp-qa-role {
    color: var(--muted, #5D675F); font-size: .7rem; font-weight: 600;
    line-height: 1.2; margin: 0 0 .1rem;
}
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageAvatarUser"],
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageAvatarCustom"] { flex: 0 0 auto; }
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageAvatarCustom"] {
    width: 2rem !important; height: 2rem !important; min-width: 2rem !important;
    display: inline-flex; align-items: center; justify-content: center;
    border-radius: 999px !important; background: #E2E9DF !important;
}
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageAvatarUser"] > div,
[class~="st-key-rp-qa-dock"] [data-testid="stChatMessageAvatarCustom"] > div {
    width: 1.65rem !important; height: 1.65rem !important; min-width: 1.65rem !important;
    border-radius: 999px;
}
[class~="st-key-rp-qa-dock"] [data-testid="stForm"] { border: 0 !important; padding: 0 !important; }
[class~="st-key-rp-qa-dock"] textarea { min-height: 72px !important; }
[class~="st-key-rp-qa-dock"] [class*="st-key-rp_qa_send_"] { display: flex; justify-content: flex-end; }
[class~="st-key-rp-qa-dock"] [class*="st-key-rp_qa_send_"] button {
    width: 2.5rem !important; height: 2.5rem !important; min-height: 2.5rem !important;
    padding: 0 !important; border-radius: 999px !important;
    display: inline-flex; align-items: center; justify-content: center;
}
[class~="st-key-rp-qa-dock"] [class*="st-key-rp_qa_send_"] button p {
    position: absolute !important; width: 1px !important; height: 1px !important;
    padding: 0 !important; margin: -1px !important; overflow: hidden !important;
    clip: rect(0,0,0,0) !important; white-space: nowrap !important; border: 0 !important;
}
[class~="st-key-rp-qa-dock"] [data-testid="stCaptionContainer"] { margin-bottom: .1rem; }
</style>
"""

_DOCK_JS = """
<script>
(function(){
  const pdoc = window.parent.document;
  function insertNewline(textarea){
    const start = textarea.selectionStart ?? textarea.value.length;
    const end = textarea.selectionEnd ?? textarea.value.length;
    const next = textarea.value.slice(0, start) + "\\n" + textarea.value.slice(end);
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
    setter.call(textarea, next);
    textarea.dispatchEvent(new Event("input", {bubbles:true}));
    textarea.setSelectionRange(start + 1, start + 1);
  }
  function attach(){
    const dock = pdoc.querySelector('[class~="st-key-rp-qa-dock"]');
    if(!dock) return;
    const textarea = dock.querySelector('textarea');
    const button = dock.querySelector('[class*="st-key-rp_qa_send_"] button') || dock.querySelector('[data-testid="stFormSubmitButton"] button');
    if(!textarea || !button || textarea.dataset.rpEnterBound === '1') return;
    textarea.dataset.rpEnterBound = '1';
    textarea.addEventListener('keydown', function(ev){
      if(ev.key !== 'Enter' || ev.isComposing || ev.keyCode === 229) return;
      if(ev.ctrlKey || ev.metaKey || ev.shiftKey){
        ev.preventDefault();
        ev.stopPropagation();
        insertNewline(textarea);
        return;
      }
      ev.preventDefault();
      ev.stopPropagation();
      button.click();
    }, true);
  }
  attach();
  new MutationObserver(attach).observe(pdoc.body, {childList:true, subtree:true});
})();
</script>
"""


def _close(project_id: str) -> None:
    st.session_state.pop("_rp_qa_dialog_open", None)


def show_qa_dialog(
    services: dict,
    project_id: str,
    *,
    selected_node_id: str | None = None,
    selected_flow_id: str | None = None,
    context_label: str | None = None,
) -> None:
    chat = services["chat"]
    history = chat.load_history(project_id)

    st.markdown(_DOCK_CSS, unsafe_allow_html=True)
    with st.container(key="rp-qa-dock"):
        with st.container(key="rp-qa-dock-head"):
            head = st.columns([12, 1], gap="small", vertical_alignment="center")
            with head[0]:
                st.markdown('<div class="rp-qa-title">询问 CodeAgent</div>', unsafe_allow_html=True)
                if context_label:
                    st.caption(f"当前上下文：{context_label}")
            with head[1]:
                if st.button("关闭", icon=":material/close:", key=f"rp_qa_close_{project_id}", help="关闭对话"):
                    _close(project_id)
                    st.rerun()

        with st.container(height=310, border=False):
            if not history:
                st.caption("可以问调用关系、函数输入输出、模块职责或具体实现；回答会基于当前索引和源码。")
            for message in history[-40:]:
                is_user = message.get("role") == "user"
                with st.chat_message(
                    "你" if is_user else "CodeAgent",
                    avatar=":material/person:" if is_user else ":material/smart_toy:",
                ):
                    role_label = "你" if is_user else "CodeAgent"
                    st.markdown(
                        f'<div class="rp-qa-role">{role_label}</div>\n\n{message.get("content") or ""}',
                        unsafe_allow_html=True,
                    )

        with st.form(f"rp_qa_form_{project_id}", clear_on_submit=True, enter_to_submit=False, border=False):
            composer = st.columns([10, 1.55], vertical_alignment="bottom", gap="small")
            with composer[0]:
                question = st.text_area(
                    "向 CodeAgent 提问",
                    key=f"rp_qa_question_{project_id}",
                    height=76,
                    placeholder="例如：main 到 calculate_total 的调用链是什么？这个函数接收什么、返回什么？",
                    label_visibility="collapsed",
                )
            with composer[1]:
                submitted = st.form_submit_button(
                    "发送",
                    icon=":material/arrow_upward:",
                    help="发送（Enter）；Ctrl+Enter 换行",
                    type="primary",
                    use_container_width=True,
                    key=f"rp_qa_send_{project_id}",
                )

        if submitted:
            if not question.strip():
                st.error("请输入问题。")
                return
            try:
                with st.spinner("CodeAgent 正在检索源码与索引..."):
                    chat.ask(
                        project_id,
                        question.strip(),
                        selected_node_id=selected_node_id,
                        selected_flow_id=selected_flow_id,
                    )
            except Exception as exc:
                error_block(exc, "CodeAgent 回答失败")
            else:
                st.rerun()

    components.html(_DOCK_JS, height=0)
