import html
from datetime import date, timedelta
from pathlib import Path

import streamlit as st
from tools.pdf_reader import extract_pdf_text
from tools.pdf_writer import notes_to_pdf
from study_agents.teaching_agent import stream_ai
from study_agents.notes_agent import generate_notes, STYLES
from study_agents.llm import AIUnavailable
from study_agents.planner_agent import generate_plan, MAX_DAYS
from database.database import (
    init_db, add_task, add_tasks, get_tasks, set_done, delete_task,
    clear_completed, task_counts, minutes_by_weekday,
)

st.set_page_config(page_title="StudyMind AI", page_icon="📚", layout="wide")

# ---------- Data ----------
USER_NAME = "Student"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FEATURES = {
    "AI Study Chat": "Ask anything and get step-by-step explanations.",
    "PDF Analyzer": "Upload a PDF and pull out its text.",
    "Smart Notes": "Turn study material into short, organized notes.",
    "Quiz Generator": "Practice with questions made from your material.",
    "Research Assistant": "Explore a topic and structure your findings.",
    "Study Planner": "Set goals and plan your study week.",
}
PAGES = ["Dashboard"] + list(FEATURES)

# ---------- Styling ----------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=DM+Sans:wght@400;500;600&display=swap');

    :root {
        --bg:#060C24; --panel:#0E1A47; --blue:#2B59FF; --sky:#00C2FF;
        --text:#EAF0FF; --muted:#9FB3E8; --line:rgba(120,160,255,.25);
    }
    @property --angle { syntax:'<angle>'; initial-value:0deg; inherits:false; }

    /* ===== Keyframes: one distinct animation per kind of element ===== */
    @keyframes spin    { to { --angle:360deg; } }                                   /* cards: rotating border light */
    @keyframes aurora  { 0%,100% { background-position:0% 0; } 50% { background-position:100% 0; } } /* hero */
    @keyframes shine   { from { background-position:200% 0, 0 0; } to { background-position:-100% 0, 0 0; } } /* buttons */
    @keyframes breathe { 0%,100% { box-shadow:0 0 4px rgba(0,194,255,.3); } 50% { box-shadow:0 0 30px rgba(0,194,255,.75); } } /* upload/alerts */
    @keyframes pulse   { from { filter:brightness(1); } to { filter:brightness(1.7) saturate(1.3); } } /* chart bars */
    @keyframes flow    { to { background-position:200% 0; } }                       /* card titles */

    html, body, [class*="css"], .stApp { font-family:'DM Sans', sans-serif; color:var(--text); }

    .stApp {
        background:
            radial-gradient(circle at 15% 10%, rgba(43,89,255,.28) 0%, transparent 38%),
            radial-gradient(circle at 90% 85%, rgba(0,194,255,.18) 0%, transparent 40%),
            linear-gradient(rgba(120,160,255,.06) 1px, transparent 1px) 0 0 / 32px 32px,
            linear-gradient(90deg, rgba(120,160,255,.06) 1px, transparent 1px) 0 0 / 32px 32px,
            var(--bg);
        background-attachment:fixed;
    }
    #MainMenu, footer, header[data-testid="stHeader"] { visibility:hidden; }
    .block-container { padding-top:2.2rem; max-width:1150px; }
    h1, h2, h3, h4 { font-family:'Bricolage Grotesque', sans-serif; letter-spacing:-0.02em; color:#fff; }
    p, label, li, [data-testid="stCaptionContainer"] { color:var(--muted); }
    label p { color:#CFE0FF !important; }

    /* ===== Feature cards: a bright light travels around the border ===== */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border:2px solid transparent; border-radius:16px;
        background:linear-gradient(#0E1A47,#0E1A47) padding-box,
                   conic-gradient(from var(--angle), #1B2F7A, #1B2F7A) border-box;
        transition:transform .35s ease, box-shadow .35s ease;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        background:linear-gradient(#0E1A47,#112059) padding-box,
                   conic-gradient(from var(--angle), #2B59FF, #00C2FF, #8B5CFF, #00C2FF, #2B59FF) border-box;
        animation:spin 2.4s linear infinite;
        transform:translateY(-4px);
        box-shadow:0 0 30px rgba(0,194,255,.3);
    }
    .card-title { font-family:'Bricolage Grotesque'; font-weight:700; font-size:1.15rem; margin-bottom:0.25rem; color:#fff; }
    .card-text { color:var(--muted); font-size:0.92rem; min-height:2.6rem; transition:color .3s ease; }
    [data-testid="stVerticalBlockBorderWrapper"]:hover .card-text { color:#fff; }
    /* card title: colour flows through the letters */
    [data-testid="stVerticalBlockBorderWrapper"]:hover .card-title {
        background:linear-gradient(90deg,#fff,#7FE3FF,#fff,#7FE3FF); background-size:200% 100%;
        -webkit-background-clip:text; background-clip:text; color:transparent; animation:flow 2s linear infinite;
    }

    /* ===== Stats: colour rises from the bottom like a filling bar ===== */
    .stats { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:1.8rem; }
    .stat {
        padding:1.1rem 1.3rem; border-radius:14px; border:1px solid var(--line);
        background-color:#0E1A47; background-image:linear-gradient(0deg,#2B59FF,#00C2FF);
        background-repeat:no-repeat; background-position:bottom; background-size:100% 0%;
        transition:background-size .5s ease, transform .3s ease, border-color .3s ease;
    }
    .stat:hover { background-size:100% 100%; transform:translateY(-3px); border-color:var(--sky); }
    .stat b { display:block; font-family:'Bricolage Grotesque'; font-size:1.9rem; line-height:1.1; color:#fff; }
    .stat span { color:var(--muted); font-size:0.88rem; transition:color .3s ease; }
    .stat:hover span { color:#fff; }

    /* ===== Hero: aurora, the colours drift back and forth ===== */
    .focus {
        background:linear-gradient(120deg,#0A1A5C,#2B59FF,#00C2FF,#8B5CFF,#2B59FF,#0A1A5C); background-size:300% 100%; background-position:0% 0;
        border:1px solid var(--line); border-radius:20px; padding:2rem 2.2rem; margin:0.6rem 0 1.6rem;
        transition:transform .35s ease, box-shadow .35s ease;
    }
    .focus:hover { animation:aurora 5s ease-in-out infinite; transform:translateY(-3px); box-shadow:0 18px 44px rgba(0,194,255,.4); }
    .focus h1 { color:#fff; font-size:2.4rem; margin:0 0 0.4rem; }
    .focus p { color:#E3EEFF; margin:0; max-width:46ch; font-size:1.02rem; line-height:1.55; }

    /* ===== Chart bars: pulse brighter ===== */
    .week { display:flex; align-items:flex-end; gap:10px; height:130px; margin-top:0.8rem; }
    .bar { flex:1; display:flex; flex-direction:column; align-items:center; gap:6px; height:100%; justify-content:flex-end; }
    .bar i { width:100%; background:linear-gradient(180deg,#2B59FF,#13246B); border-radius:8px 8px 3px 3px; display:block; }
    .bar:hover i { animation:pulse .7s ease-in-out infinite alternate; box-shadow:0 8px 20px rgba(0,194,255,.45); }
    .bar.today i { background:linear-gradient(180deg,#00C2FF,#2B59FF); }
    .bar span { font-size:0.78rem; color:var(--muted); }

    /* ===== Upload area and alerts: glow breathes ===== */
    [data-testid="stFileUploaderDropzone"], [data-testid="stAlert"] {
        background-image:linear-gradient(135deg,#0E1A47,#13246B); border:1px solid var(--line); border-radius:14px;
    }
    [data-testid="stFileUploaderDropzone"]:hover, [data-testid="stAlert"]:hover { animation:breathe 1.6s ease-in-out infinite; border-color:var(--sky); }
    [data-testid="stAlert"] *, [data-testid="stFileUploaderDropzone"] * { color:#fff !important; }

    /* ===== Sidebar: colour fills left to right ===== */
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#040920 0%,#0A1A5C 65%,#0B4F9E 100%); border-right:1px solid var(--line); }
    [data-testid="stSidebar"] * { color:#fff; }
    .brand { font-family:'Bricolage Grotesque'; font-weight:700; font-size:1.4rem; margin:0.2rem 0 1.2rem; }
    .nav-label { color:var(--muted); font-size:.72rem; font-weight:700; letter-spacing:.12em; margin:0 0 .45rem; }
    [data-testid="stSidebar"] div[role="radiogroup"] { gap:4px; }
    [data-testid="stSidebar"] div[role="radiogroup"] label {
        padding:0.6rem 0.9rem; border-radius:10px; width:100%; cursor:pointer;
        background:linear-gradient(90deg,#2B59FF,#00C2FF) no-repeat left / 0% 100%;
        transition:background-size .45s ease, padding-left .3s ease;
    }
    [data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child { display:none; }
    [data-testid="stSidebar"] div[role="radiogroup"] label:hover { background-size:100% 100%; padding-left:1.25rem; }
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) { background-size:100% 100%; box-shadow:0 6px 18px rgba(0,194,255,.4); }
    [data-testid="stSidebar"] div[role="radiogroup"] label p { color:#fff !important; }

    /* ===== Buttons: a light shine sweeps across ===== */
    .stButton > button, .stDownloadButton > button, [data-testid="stFileUploaderDropzone"] button {
        border-radius:10px; border:none; color:#fff; font-weight:600;
        background:linear-gradient(110deg,transparent 35%,rgba(255,255,255,.6) 50%,transparent 65%) 200% 0 / 250% 100% no-repeat,
                   linear-gradient(120deg,#2B59FF,#00C2FF);
        transition:transform .25s ease, box-shadow .25s ease;
    }
    .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFileUploaderDropzone"] button:hover {
        animation:shine .9s ease; transform:translateY(-2px); box-shadow:0 8px 20px rgba(0,194,255,.5); color:#fff;
    }
    .stButton > button p, .stDownloadButton > button p { color:#fff !important; }
    .stButton > button:focus-visible { outline:3px solid var(--sky); }

    /* ===== Chat ===== */
    [data-testid="stChatMessage"] { background:rgba(14,26,71,.75); border:1px solid var(--line); border-radius:14px; padding:0.9rem 1rem; transition:border-color .3s ease, box-shadow .3s ease; }
    [data-testid="stChatMessage"]:hover { border-color:var(--sky); box-shadow:0 0 22px rgba(0,194,255,.25); }
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color:#EAF0FF; }
    [data-testid="stBottom"], [data-testid="stBottom"] > div { background:transparent; }
    [data-testid="stChatInput"] { background:#0A1438; border:1px solid var(--line); border-radius:14px; }
    [data-testid="stChatInput"] textarea { color:#EAF0FF; }
    [data-testid="stChatInput"]:focus-within { border-color:var(--sky); box-shadow:0 0 0 2px rgba(0,194,255,.3); }

    /* ===== Select boxes: blue gradient field, glowing on hover ===== */
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div,
    [data-baseweb="select"] > div {
        background:linear-gradient(135deg,#0E1A47 0%,#16307F 100%) !important;
        border:1px solid rgba(0,194,255,.45) !important; border-radius:10px !important;
        color:#EAF0FF !important;
        transition:box-shadow .3s ease, border-color .3s ease;
    }
    [data-baseweb="select"] > div:hover, [data-baseweb="select"] > div:focus-within {
        border-color:#00C2FF !important; box-shadow:0 0 0 2px rgba(0,194,255,.28), 0 0 22px rgba(0,194,255,.3);
    }
    [data-baseweb="select"] *, [data-baseweb="select"] input { color:#EAF0FF !important; -webkit-text-fill-color:#EAF0FF !important; }
    [data-baseweb="select"] svg { fill:#7FE3FF !important; }
    /* dropdown list */
    [data-baseweb="popover"] > div, [data-baseweb="popover"] ul, [data-baseweb="menu"] {
        background:#0E1A47 !important; border:1px solid rgba(0,194,255,.35); border-radius:10px;
    }
    [data-baseweb="popover"] li, [role="option"] { background:transparent !important; color:#EAF0FF !important; transition:background .25s ease; }
    [data-baseweb="popover"] li:hover, [role="option"]:hover { background:linear-gradient(90deg,#2B59FF,#00C2FF) !important; }
    [role="option"][aria-selected="true"] { background:rgba(43,89,255,.4) !important; }

    /* ===== Study Planner ===== */
    .progress-top { display:flex; justify-content:space-between; color:var(--muted); font-size:.9rem; margin:.4rem 0 .35rem; }
    .progress { height:12px; border-radius:99px; background:#0E1A47; border:1px solid var(--line); overflow:hidden; margin-bottom:1.2rem; }
    .progress i { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#2B59FF,#00C2FF,#2B59FF); background-size:200% 100%; animation:flow 3s linear infinite; transition:width .6s ease; }
    .day-head { font-family:'Bricolage Grotesque'; font-weight:700; font-size:1.02rem; color:#7FE3FF; margin:1.1rem 0 .45rem; }
    .task { padding:.6rem .95rem; border:1px solid var(--line); border-radius:12px; background:linear-gradient(135deg,#0E1A47,#13246B); transition:transform .3s ease, border-color .3s ease, box-shadow .3s ease; }
    .task:hover { transform:translateX(5px); border-color:var(--sky); box-shadow:-4px 0 0 var(--sky), 0 0 20px rgba(0,194,255,.25); }
    .task b { display:block; color:#fff; font-weight:600; }
    .task span { color:var(--muted); font-size:.85rem; }
    .task.done { opacity:.65; }
    .task.done b { text-decoration:line-through; color:#8FA3D8; }
    [data-baseweb="input"], [data-baseweb="base-input"] { background:transparent !important; }
    [data-baseweb="input"] > div, [data-baseweb="input"] input, [data-baseweb="base-input"] input {
        background:#0A1438 !important; color:#EAF0FF !important; -webkit-text-fill-color:#EAF0FF !important; border-color:rgba(120,160,255,.25) !important;
    }
    [data-baseweb="input"]:focus-within > div { border-color:var(--sky) !important; box-shadow:0 0 0 2px rgba(0,194,255,.3); }
    [data-testid="stNumberInput"] button { background:#13246B !important; color:#fff !important; }

    /* ===== Inputs ===== */
    .stTextArea textarea, .stTextInput input { background:#0A1438; color:#EAF0FF; border:1px solid var(--line); border-radius:10px; }
    .stTextArea textarea:focus, .stTextInput input:focus { border-color:var(--sky); box-shadow:0 0 0 2px rgba(0,194,255,.3); }

    @media (max-width: 800px) { .stats { grid-template-columns:repeat(2,1fr); } .focus h1 { font-size:1.8rem; } }
    @media (prefers-reduced-motion: reduce) { *, *:hover { animation:none !important; transition:none !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()

# ---------- Navigation ----------
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def go(page: str):
    st.session_state.page = page


with st.sidebar:
    st.markdown('<div class="brand">StudyMind AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="nav-label">WORKSPACE</div>', unsafe_allow_html=True)
    st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")

page = st.session_state.page


# ---------- Pages ----------
def feature_card(name: str, key: str):
    with st.container(border=True):
        st.markdown(
            f'<div class="card-title">{name}</div><div class="card-text">{FEATURES[name]}</div>',
            unsafe_allow_html=True,
        )
        st.button("Open", key=key, on_click=go, args=(name,))


def dashboard():
    st.markdown(
        f"""
        <div class="focus">
            <h1>Welcome back, {USER_NAME}</h1>
            <p>Pick up where you left off: upload a PDF to start a session, or ask the AI tutor about a topic you're stuck on.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    minutes = minutes_by_weekday()
    stats = [
        ("Study materials", 0),
        ("Notes created", 0),
        ("Quizzes completed", 0),
        ("Hours this week", round(sum(minutes) / 60, 1)),
    ]
    cells = "".join(f'<div class="stat"><b>{v}</b><span>{k}</span></div>' for k, v in stats)
    st.markdown(f'<div class="stats">{cells}</div>', unsafe_allow_html=True)

    left, right = st.columns([2, 1], gap="medium")
    with left:
        feature_card("PDF Analyzer", "c_pdf")
    with right:
        feature_card("AI Study Chat", "c_chat")

    cols = st.columns(4, gap="medium")
    for col, name in zip(cols, ["Smart Notes", "Quiz Generator", "Research Assistant", "Study Planner"]):
        with col:
            feature_card(name, f"c_{name}")

    st.markdown("### This week")
    st.caption("Minutes of tasks you marked done in the Study Planner.")
    peak = max(minutes) or 1
    bars = "".join(
        f'<div class="bar {"today" if i == date.today().weekday() else ""}" title="{m} min">'
        f'<i style="height:{max(6, int(m / peak * 100))}%"></i><span>{DAYS[i]}</span></div>'
        for i, m in enumerate(minutes)
    )
    st.markdown(f'<div class="week">{bars}</div>', unsafe_allow_html=True)


def pdf_analyzer():
    st.markdown("## PDF Analyzer")
    st.caption("Upload a PDF with selectable text. Scanned pages need OCR, which is not added yet.")
    uploaded = st.file_uploader("Choose a PDF", type="pdf")
    if uploaded:
        with st.spinner("Reading your PDF..."):
            try:
                text = extract_pdf_text(uploaded)
            except Exception as e:
                st.error(f"Could not read this file: {e}")
                return
        if not text or not text.strip():
            st.warning("No selectable text found. This PDF may be scanned images.")
            return
        st.success("Text extracted.")
        st.download_button("Download as .txt", text, file_name="extracted_text.txt")
        st.text_area("Extracted text", text, height=420)


def study_chat():
    st.markdown("## AI Study Chat")
    st.caption("Ask about any subject. The tutor explains step by step.")

    if "chat" not in st.session_state:
        st.session_state.chat = []

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask a question, e.g. Explain photosynthesis simply"):
        st.session_state.chat.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            reply = st.write_stream(stream_ai(st.session_state.chat))
        st.session_state.chat.append({"role": "assistant", "content": reply})

    if st.session_state.chat and st.button("Clear chat"):
        st.session_state.chat = []
        st.rerun()


def smart_notes():
    st.markdown("## Smart Notes")
    st.caption("Upload a PDF or paste text, pick a style, and get organized notes.")

    uploaded = st.file_uploader("Upload a PDF (optional)", type="pdf", key="notes_pdf")
    pasted = st.text_area("Or paste your study text", height=160, key="notes_text")
    style = st.selectbox("Notes style", list(STYLES))

    if st.button("Generate notes"):
        text = ""
        title = "Study Notes"
        if uploaded:
            title = Path(uploaded.name).stem.replace("_", " ").replace("-", " ").title()
            try:
                text = extract_pdf_text(uploaded)
            except Exception as e:
                st.error(f"Could not read this PDF: {e}")
                return
        elif pasted.strip():
            text = pasted

        if not text.strip():
            st.warning("Please upload a PDF with selectable text, or paste some text.")
            return

        with st.spinner("Writing your notes..."):
            try:
                notes, truncated = generate_notes(text, style)
            except AIUnavailable as e:
                st.error(str(e))
                return
            except Exception as e:
                st.error(f"Could not generate notes: {e}")
                return
        st.session_state.notes_result = notes
        st.session_state.notes_truncated = truncated
        try:
            subtitle = f"{style}  |  {date.today():%d %b %Y}"
            st.session_state.notes_pdf_bytes = notes_to_pdf(notes, title, subtitle)
            slug = title.lower().replace(" ", "_")
            st.session_state.notes_pdf_name = "study_notes.pdf" if title == "Study Notes" else f"{slug}_notes.pdf"
        except Exception:
            st.session_state.notes_pdf_bytes = None

    if st.session_state.get("notes_result"):
        if st.session_state.get("notes_truncated"):
            st.warning("The document was extremely long, so only the first part was used.")
        st.markdown("### Your notes")
        st.markdown(st.session_state.notes_result)
        pdf_col, md_col, _ = st.columns([1, 1, 2])
        with pdf_col:
            if st.session_state.get("notes_pdf_bytes"):
                st.download_button(
                    "Download PDF",
                    st.session_state.notes_pdf_bytes,
                    file_name=st.session_state.get("notes_pdf_name", "study_notes.pdf"),
                    mime="application/pdf",
                )
            else:
                st.caption("PDF could not be created.")
        with md_col:
            st.download_button("Download .md", st.session_state.notes_result, file_name="study_notes.md")


def _add_task_cb():
    title = st.session_state.get("pl_title", "").strip()
    if not title:
        st.session_state.pl_msg = ("warning", "Write a task name first.")
        return
    add_task(title, st.session_state.get("pl_subject", ""), st.session_state.pl_due, st.session_state.pl_minutes)
    st.session_state.pl_title = ""
    st.session_state.pl_msg = ("success", "Task added.")


def _toggle_cb(task_id: int, done: bool):
    set_done(task_id, done)


def _accept_plan_cb():
    add_tasks(st.session_state.plan_preview)
    count = len(st.session_state.plan_preview)
    st.session_state.plan_preview = None
    st.session_state.pl_msg = ("success", f"Added {count} tasks to your planner.")


def _day_label(day: date, has_open: bool) -> str:
    today = date.today()
    if day == today:
        return "Today"
    if day == today + timedelta(days=1):
        return "Tomorrow"
    label = f"{day:%a %d %b}"
    return f"{label} (overdue)" if day < today and has_open else label


def study_planner():
    st.markdown("## Study Planner")
    st.caption("Add tasks yourself or let the AI build a plan, then mark them done as you go.")

    if msg := st.session_state.pop("pl_msg", None):
        (st.success if msg[0] == "success" else st.warning)(msg[1])

    total, done = task_counts()
    pct = int(done / total * 100) if total else 0
    st.markdown(
        f'<div class="progress-top"><span>Progress</span><span>{done} of {total} tasks done</span></div>'
        f'<div class="progress"><i style="width:{pct}%"></i></div>',
        unsafe_allow_html=True,
    )

    # --- Add a task ---
    st.markdown("### Add a task")
    c1, c2, c3, c4 = st.columns([3, 2, 2, 1.4])
    c1.text_input("Task", placeholder="e.g. Solve chapter 4 problems", key="pl_title")
    c2.text_input("Subject", placeholder="e.g. Maths", key="pl_subject")
    c3.date_input("Due date", value=date.today(), key="pl_due")
    c4.number_input("Minutes", min_value=5, max_value=480, value=30, step=5, key="pl_minutes")
    st.button("Add task", on_click=_add_task_cb)

    # --- AI plan ---
    st.markdown("### Plan with AI")
    st.text_input("Subjects (comma separated)", placeholder="Maths, Physics, Chemistry", key="ai_subjects")
    a, b = st.columns(2)
    a.date_input("Exam date", value=date.today() + timedelta(days=14), min_value=date.today() + timedelta(days=1), key="ai_exam")
    b.number_input("Study hours per day", min_value=0.5, max_value=12.0, value=2.0, step=0.5, key="ai_hours")
    st.text_area("Anything the AI should know? (optional)", placeholder="Weak in organic chemistry. Prefer revision on weekends.", height=90, key="ai_focus")

    if st.button("Generate plan"):
        names = [x.strip() for x in st.session_state.ai_subjects.split(",") if x.strip()]
        if not names:
            st.warning("Enter at least one subject.")
        else:
            with st.spinner("Building your plan..."):
                try:
                    plan, last_day = generate_plan(names, st.session_state.ai_exam, st.session_state.ai_hours, st.session_state.ai_focus)
                    st.session_state.plan_preview = plan
                    st.session_state.plan_last_day = last_day
                except ValueError as e:
                    st.warning(str(e))
                except AIUnavailable as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Could not generate a plan: {e}")

    preview = st.session_state.get("plan_preview")
    if preview:
        st.markdown("#### Preview")
        if st.session_state.get("plan_last_day") and st.session_state.ai_exam - date.today() > timedelta(days=MAX_DAYS):
            st.caption(f"Plans cover up to {MAX_DAYS} days at a time. This one runs until {st.session_state.plan_last_day:%d %b}.")
        by_day: dict[date, list[dict]] = {}
        for t in preview:
            by_day.setdefault(t["due_date"], []).append(t)
        lines = []
        for day, items in by_day.items():
            lines.append(f"**{day:%a %d %b}**")
            lines += [f"- {t['subject']}: {t['title']} ({t['minutes']} min)" if t["subject"] else f"- {t['title']} ({t['minutes']} min)" for t in items]
            lines.append("")
        st.markdown("\n".join(lines))
        k1, k2, _ = st.columns([1.3, 1, 3])
        k1.button("Add all to my tasks", on_click=_accept_plan_cb)
        if k2.button("Discard"):
            st.session_state.plan_preview = None
            st.rerun()

    # --- Task list ---
    st.markdown("### Your tasks")
    tasks = get_tasks()
    if not tasks:
        st.info("No tasks yet. Add one above or generate a plan.")
        return

    by_date: dict[str, list] = {}
    for t in tasks:
        by_date.setdefault(t["due_date"], []).append(t)
    for due, items in by_date.items():
        day = date.fromisoformat(due)
        has_open = any(not t["done"] for t in items)
        st.markdown(f'<div class="day-head">{_day_label(day, has_open)}</div>', unsafe_allow_html=True)
        for t in items:
            col_text, col_done, col_del = st.columns([9, 1, 1])
            meta = " &middot; ".join(x for x in [html.escape(t["subject"]), f'{t["minutes"]} min'] if x)
            col_text.markdown(
                f'<div class="task {"done" if t["done"] else ""}"><b>{html.escape(t["title"])}</b><span>{meta}</span></div>',
                unsafe_allow_html=True,
            )
            col_done.button("↩" if t["done"] else "✓", key=f"done_{t['id']}", on_click=_toggle_cb,
                            args=(t["id"], not t["done"]), help="Undo" if t["done"] else "Mark done")
            col_del.button("✕", key=f"del_{t['id']}", on_click=delete_task, args=(t["id"],), help="Delete task")

    if any(t["done"] for t in tasks):
        st.button("Clear completed tasks", on_click=clear_completed)


def placeholder(name: str):
    st.markdown(f"## {name}")
    st.info(f"{FEATURES[name]} This tool is coming soon.")


if page == "Dashboard":
    dashboard()
elif page == "PDF Analyzer":
    pdf_analyzer()
elif page == "AI Study Chat":
    study_chat()
elif page == "Smart Notes":
    smart_notes()
elif page == "Study Planner":
    study_planner()
else:
    placeholder(page)