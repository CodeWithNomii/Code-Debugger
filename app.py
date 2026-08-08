import streamlit as st
import sqlite3
import os
import json
from datetime import datetime
from dotenv import load_dotenv

# Load local .env file automatically in the strict background
load_dotenv()

from db import init_db, save_review, get_history
from code_analyzer import analyze_code

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Nomi Code Debugger",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Syne', sans-serif;
    background: #0d0f14;
    color: #e2e8f0;
}

.stApp { background: #0d0f14; }

.welcome-banner {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 2rem;
    margin-bottom: 2rem;
    text-align: center;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
}

.hero-title {
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #f472b6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -1px;
    margin-bottom: 0.5rem;
}

.hero-sub {
    color: #94a3b8;
    font-size: 1.1rem;
    font-weight: 400;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #161a24 !important;
    border: 1px solid #1e2535 !important;
    border-radius: 14px !important;
    padding: 1.5rem !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}

.badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    margin-right: 6px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.badge-bug    { background: #450a0a; color: #f87171; border: 1px solid #7f1d1d; }
.badge-warn   { background: #431407; color: #fb923c; border: 1px solid #7c2d12; }
.badge-tip    { background: #052e16; color: #4ade80; border: 1px solid #14532d; }
.badge-info   { background: #0c1a3a; color: #60a5fa; border: 1px solid #1e3a5f; }

.section-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #38bdf8;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 0.6rem;
    font-weight: 700;
}

.stTextArea textarea {
    background: #111827 !important;
    border: 1px solid #1e2535 !important;
    border-radius: 10px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.88rem !important;
    color: #e2e8f0 !important;
}

.stButton > button {
    background: linear-gradient(135deg, #38bdf8, #818cf8) !important;
    color: #0d0f14 !important;
    font-weight: 700 !important;
    font-family: 'Syne', sans-serif !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.7rem 2rem !important;
    font-size: 1rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 12px rgba(56, 189, 248, 0.2);
}

.stButton > button:hover { 
    opacity: 0.9 !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(56, 189, 248, 0.3);
}

.stSelectbox > div > div {
    background: #161a24 !important;
    border: 1px solid #1e2535 !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    cursor: pointer !important;
}

/* Make sure the pointer cursor applies to the actual BaseWeb select
   control and everything inside it (text, icon, dropdown arrow) */
.stSelectbox [data-baseweb="select"],
.stSelectbox [data-baseweb="select"] * {
    cursor: pointer !important;
}

hr { border-color: #1e2535 !important; }
</style>
""", unsafe_allow_html=True)

# ── DB init ───────────────────────────────────────────────────────────────────
init_db()

# ── Welcome Header Banner ──────────────────────────────────────────────────────
st.markdown("""
<div class="welcome-banner">
    <div class="hero-title">🚀 Welcome to Nomi Code Debugger</div>
    <div class="hero-sub">AI-Powered Syntax Validation, Architecture Auditing & Smart Refactoring</div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")

    # HIDDEN ENGINE: Grabs the key directly from environment memory. No UI fields!
    backend_hidden_key = os.environ.get("GEMINI_API_KEY", "")

    language = st.selectbox(
        "Source Language",
        ["Python", "JavaScript", "TypeScript", "Java", "C++", "C", "Go", "Rust", "PHP", "Ruby"],
    )

    review_depth = st.selectbox(
        "Analysis Depth",
        ["Quick Scan", "Standard Review", "Deep Audit"],
    )

    st.markdown("---")
    st.markdown("### 📜 Debugging History")

    if st.button("🗑️ Clear Local History Logs", use_container_width=True):
        try:
            conn = sqlite3.connect(os.path.join(os.path.dirname(__file__), "reviews.db"))
            conn.execute("DELETE FROM reviews")
            conn.commit()
            conn.close()
            st.success("History logs wiped out successfully!")
            st.rerun()
        except Exception as e:
            st.error(f"Could not clear DB: {e}")

    history = get_history(limit=8)
    for item in history:
        ts = item["created_at"][:16].replace("T", " ")
        lang_tag = item["language"]
        with st.container():
            if st.button(f"🗂 {lang_tag} · {ts}", key=f"hist_{item['id']}", use_container_width=True):
                st.session_state["loaded_review"] = item

# ── Main Workspace ─────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1], gap="large")

with col_left:
    st.markdown('<div class="section-label">Source Input</div>', unsafe_allow_html=True)
    
    code_input = st.text_area(
        label="Source Input Editor Workspace",
        label_visibility="collapsed",
        height=420,
        placeholder=" Paste target source script execution blocks here...",
        key="code_input",
    )

    def clear_workspace():
        """Empty the code editor and drop any loaded history view."""
        st.session_state["code_input"] = ""
        st.session_state.pop("loaded_review", None)

    btn_col1, btn_col2 = st.columns([2, 1])
    with btn_col1:
        run_btn = st.button("⚡ Run Diagnostics", use_container_width=True)
    with btn_col2:
        st.button(
            "🧹 Clear Code",
            use_container_width=True,
            on_click=clear_workspace,
        )

with col_right:
    # ── Load from history ────────────────────────────────────────────────────
    if "loaded_review" in st.session_state:
        item = st.session_state.pop("loaded_review")
        st.markdown('<div class="section-label">Historical Record View</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(item["result"])

    # ── New analysis ─────────────────────────────────────────────────────────
    elif run_btn:
        if not backend_hidden_key:
            st.error("⚠️ Security Error: Missing API key context. Please verify your hidden `.env` configuration file contains your key.")
        elif not code_input.strip():
            st.warning("Workspace context empty. Please fill source data.")
        else:
            with st.spinner("🧠 Nomi Debugger running diagnostics..."):
                try:
                    result_md = analyze_code(
                        code=code_input,
                        language=language,
                        depth=review_depth,
                        api_key=backend_hidden_key,
                    )

                    save_review(
                        code=code_input,
                        language=language,
                        depth=review_depth,
                        result=result_md,
                    )

                    st.markdown('<div class="section-label">Telemetry Output Diagnostics</div>', unsafe_allow_html=True)
                    with st.container(border=True):
                        st.markdown(result_md)
                except Exception as e:
                    # analyze_code() already converts SDK/network errors into a
                    # short, point-to-point message (see code_analyzer.format_error).
                    # Show that short message by default, and keep the raw
                    # exception tucked away for anyone who wants full detail.
                    st.error(f"**Analysis failed**\n\n{e}")
                    with st.expander("Show technical details"):
                        st.code(repr(e.__cause__) if e.__cause__ else repr(e))

    else:
        st.markdown('<div class="section-label">Output Target View</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("""
            <div style="min-height:360px; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; gap:1.2rem;">
                <div style="font-size:3.5rem;">🛡️</div>
                <div style="font-size:1.2rem; font-weight:700; color:#e2e8f0;">Workspace Standby Mode</div>
                <div style="color:#64748b; font-size:0.9rem; max-width:320px; line-height:1.4;">
                    Input compilation scripts on the left, adjust constraints, and select <b>Run Diagnostics</b>.
                </div>
                <div style="margin-top:1rem; display:flex; gap:8px; flex-wrap:wrap; justify-content:center;">
                    <span class="badge badge-bug">Bugs</span>
                    <span class="badge badge-info">Explanations</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
