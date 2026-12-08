import streamlit as st
from tools.pdf_reader import extract_pdf_text

st.set_page_config(page_title="StudyMind AI", page_icon="📚", layout="wide")

# ---------- Data (replace with SQLite values in Phase 4) ----------
USER_NAME = "Student"
STATS = [("Study materials", 0), ("Notes created", 0), ("Quizzes completed", 0), ("Hours this week", 0)]
WEEK = [("Mon", 40), ("Tue", 65), ("Wed", 20), ("Thu", 80), ("Fri", 55), ("Sat", 30), ("Sun", 10)]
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
    .stButton > button:focus-visible { outline:3px solid var(--sky); }

    /* ===== Inputs ===== */
    .stTextArea textarea, .stTextInput input { background:#0A1438; color:#EAF0FF; border:1px solid var(--line); border-radius:10px; }
    .stTextArea textarea:focus, .stTextInput input:focus { border-color:var(--sky); box-shadow:0 0 0 2px rgba(0,194,255,.3); }

    @media (max-width: 800px) { .stats { grid-template-columns:repeat(2,1fr); } .focus h1 { font-size:1.8rem; } }
    @media (prefers-reduced-motion: reduce) { *, *:hover { animation:none !important; transition:none !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Navigation ----------
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def go(page: str):
    st.session_state.page = page


with st.sidebar:
    st.markdown('<div class="brand">StudyMind AI</div>', unsafe_allow_html=True)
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

    cells = "".join(f'<div class="stat"><b>{v}</b><span>{k}</span></div>' for k, v in STATS)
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
    bars = "".join(
        f'<div class="bar {"today" if d == "Thu" else ""}"><i style="height:{h}%"></i><span>{d}</span></div>'
        for d, h in WEEK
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


def placeholder(name: str):
    st.markdown(f"## {name}")
    st.info(f"{FEATURES[name]} This tool is coming soon.")


if page == "Dashboard":
    dashboard()
elif page == "PDF Analyzer":
    pdf_analyzer()
else:
    placeholder(page)