import datetime
import html

import requests
import streamlit as st


FASTAPI_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="QuizCraft",
    page_icon="Q",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #18212f;
        --muted: #6b7280;
        --line: #e7e9ef;
        --violet: #6558d9;
        --violet-dark: #5146bd;
        --lavender: #f1efff;
        --paper: #ffffff;
        --cream: #f7f8fb;
        --green: #16866a;
    }

    .stApp {
        background: var(--cream);
        color: var(--ink);
    }

    .block-container {
        max-width: 1240px;
        padding-top: 1.15rem;
        padding-bottom: 3rem;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        background: #f0edff;
        border-right: 1px solid #ded9f7;
    }

    [data-testid="stSidebar"] > div:first-child {
        background: transparent;
    }

    [data-testid="stSidebar"] .stButton > button {
        justify-content: flex-start;
        text-align: left;
        min-height: 48px;
        padding-left: 16px;
        border-radius: 12px !important;
    }

    [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        border: 1px solid transparent !important;
        background: transparent !important;
        color: #39364e !important;
        box-shadow: none !important;
    }

    [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
        border-color: #d7d0fa !important;
        background: #e7e2ff !important;
    }

    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        border: 0 !important;
        background: var(--violet) !important;
        color: #ffffff !important;
        box-shadow: 0 6px 14px rgba(101, 88, 217, 0.2) !important;
    }

    [data-testid="stSidebar"] .stButton > button[kind="primary"] * {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }

    .topbar {
        height: 68px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 18px;
        border-bottom: 1px solid var(--line);
    }

    .brand {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.25rem;
        font-weight: 800;
        color: var(--ink);
        letter-spacing: -0.02em;
    }

    .brand-mark {
        width: 38px;
        height: 38px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 11px;
        color: white;
        background: var(--violet);
        box-shadow: 0 8px 18px rgba(101, 88, 217, 0.22);
    }

    .hero {
        position: relative;
        overflow: hidden;
        min-height: 174px;
        padding: 34px 38px;
        margin-bottom: 18px;
        border-radius: 22px;
        background:
            radial-gradient(circle at 88% 18%, rgba(255, 255, 255, 0.52) 0 52px, transparent 53px),
            linear-gradient(115deg, #e9e5ff 0%, #dcd8ff 58%, #cfd4ff 100%);
        border: 1px solid #d9d4fa;
    }

    .hero h1 {
        max-width: 700px;
        margin: 0 0 9px;
        color: #24233d;
        font-size: clamp(2rem, 3.2vw, 3.15rem);
        line-height: 1.05;
        letter-spacing: -0.045em;
    }

    .hero p {
        margin: 0;
        color: #5f6076;
        font-size: 1rem;
    }

    .hero-orb {
        position: absolute;
        right: 74px;
        bottom: -54px;
        width: 152px;
        height: 152px;
        border-radius: 50%;
        border: 22px solid rgba(101, 88, 217, 0.12);
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid var(--line) !important;
        border-radius: 18px !important;
        background: var(--paper) !important;
        box-shadow: 0 7px 24px rgba(31, 41, 55, 0.055) !important;
        padding: 22px !important;
    }

    .section-kicker {
        display: flex;
        align-items: center;
        gap: 9px;
        margin-bottom: 16px;
        color: var(--ink);
        font-size: 1.02rem;
        font-weight: 800;
    }

    .step-num {
        width: 28px;
        height: 28px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex: 0 0 auto;
        border-radius: 9px;
        color: white;
        background: var(--violet);
        font-size: 0.82rem;
    }

    .status-dot {
        margin-left: auto;
        color: var(--green);
        font-size: 0.78rem;
        font-weight: 800;
    }

    .stRadio [role="radiogroup"] {
        gap: 5px;
        background: #f0f1f5;
        border-radius: 12px;
        padding: 5px;
        width: fit-content;
    }

    .stRadio [role="radio"] {
        border: 0;
        background: transparent;
        border-radius: 9px;
        padding: 8px 12px;
        color: var(--muted);
    }

    [data-testid="stMain"] .stRadio [data-testid="stRadioOption"] > div > div:first-child {
        background: #ffffff !important;
        border: 1px solid #c8ced8 !important;
        box-shadow: none !important;
    }

    [data-testid="stMain"] .stRadio [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child,
    [data-testid="stMain"] .stRadio [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child > div {
        background: var(--violet) !important;
        border-color: var(--violet) !important;
    }

    .stRadio [data-testid="stMarkdownContainer"] p {
        font-size: 0.87rem;
        font-weight: 700;
    }

    .stTextInput input,
    .stSelectbox [data-baseweb="select"] > div,
    .stTextArea textarea {
        border-radius: 10px !important;
        border-color: #dddfe7 !important;
        background: #fbfbfd !important;
        color: var(--ink) !important;
    }

    .stSelectbox [data-baseweb="select"] *,
    .stTextInput input,
    .stTextInput input::placeholder,
    .stTextArea textarea,
    .stTextArea textarea::placeholder {
        color: #18212f !important;
        -webkit-text-fill-color: #18212f !important;
    }

    [data-testid="stChatInput"] {
        background: #ffffff !important;
        border: 1px solid #dddfe7 !important;
        border-radius: 12px !important;
        box-shadow: none !important;
    }

    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] [data-baseweb="textarea"],
    [data-testid="stChatInput"] [data-baseweb="base-input"] {
        background: #ffffff !important;
        border-color: #dddfe7 !important;
        box-shadow: none !important;
    }

    [data-testid="stChatInput"]:focus-within {
        border-color: #dddfe7 !important;
        box-shadow: none !important;
    }

    [data-testid="stChatInput"] textarea {
        background: #ffffff !important;
        color: #18212f !important;
        -webkit-text-fill-color: #18212f !important;
        caret-color: #18212f !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #6b7280 !important;
        -webkit-text-fill-color: #6b7280 !important;
    }

    [data-testid="stChatInput"] button {
        background: var(--violet) !important;
        border-radius: 10px !important;
    }

    [data-testid="stChatInput"] button:hover {
        background: var(--violet-dark) !important;
    }

    [data-testid="stChatInput"] button svg {
        fill: #ffffff !important;
        color: #ffffff !important;
    }

    .chat-user-row {
        display: flex;
        justify-content: flex-end;
        margin: 12px 0;
    }

    .chat-user-bubble {
        max-width: 82%;
        padding: 10px 14px;
        border: 1px solid #ddd6ff;
        border-radius: 16px 16px 4px 16px;
        background: #e9e5ff;
        color: #28243f;
        overflow-wrap: anywhere;
        white-space: pre-wrap;
    }

    .chat-assistant-avatar {
        width: 32px;
        height: 32px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        background: var(--violet);
        color: #ffffff;
        font-size: 0.78rem;
        font-weight: 800;
    }

    .chat-typing {
        display: flex;
        align-items: center;
        gap: 5px;
        min-height: 24px;
    }

    .chat-typing span {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--violet);
        animation: typing-bounce 1.2s infinite ease-in-out;
    }

    .chat-typing span:nth-child(2) {
        animation-delay: 0.15s;
    }

    .chat-typing span:nth-child(3) {
        animation-delay: 0.3s;
    }

    @keyframes typing-bounce {
        0%, 60%, 100% {
            transform: translateY(0);
        }
        30% {
            transform: translateY(-5px);
        }
    }

    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stFormSubmitButton"] p,
    [data-testid="stFileUploader"] p,
    [data-testid="stFileUploader"] span {
        color: #18212f !important;
    }

    [data-testid="stWidgetLabel"] label,
    [data-testid="stWidgetLabel"] span,
    [data-testid="stWidgetLabel"] p {
        color: #18212f !important;
        opacity: 1 !important;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        border-radius: 10px !important;
        min-height: 44px;
        font-weight: 800 !important;
    }

    .stButton > button[kind="secondary"] {
        background: #f7f7fa !important;
        color: #18212f !important;
        border: 1px solid #dddfe7 !important;
    }

    .stButton > button[kind="secondary"] *,
    [data-testid="stFileUploader"] button *,
    [data-testid="stFileUploader"] button {
        color: #18212f !important;
        -webkit-text-fill-color: #18212f !important;
    }

    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        border: 0 !important;
        background: var(--violet) !important;
        color: white !important;
        box-shadow: 0 8px 18px rgba(101, 88, 217, 0.18);
    }

    .stButton > button[kind="primary"] *,
    .stFormSubmitButton > button[kind="primary"] * {
        color: white !important;
        -webkit-text-fill-color: white !important;
    }

    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        background: var(--violet-dark) !important;
    }

    [data-testid="stFileUploader"] section {
        border: 1.5px dashed #cbc7ec;
        border-radius: 12px;
        background: #faf9ff;
    }

    [data-testid="stFileUploader"] button {
        border: 1px solid #18212f !important;
        background: #f7f7fa !important;
        color: #18212f !important;
        opacity: 1 !important;
    }

    [data-testid="stFileUploader"] button:hover {
        background: #eeedf4 !important;
    }

    .metric-card {
        min-height: 112px;
        padding: 18px;
        border: 1px solid var(--line);
        border-radius: 16px;
        background: white;
        box-shadow: 0 5px 18px rgba(31, 41, 55, 0.04);
    }

    .metric-card .label {
        color: var(--muted);
        font-size: 0.78rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .metric-card .value {
        margin-top: 8px;
        color: var(--ink);
        font-size: 1.75rem;
        font-weight: 850;
        line-height: 1;
    }

    .metric-card .sub {
        margin-top: 8px;
        color: var(--muted);
        font-size: 0.8rem;
    }

    .welcome-note {
        margin-bottom: 12px;
        padding: 13px 14px;
        border-radius: 12px;
        background: var(--lavender);
        color: #4d496f;
        font-size: 0.88rem;
    }

    .quiz-title {
        color: var(--ink);
        font-size: 1.25rem;
        font-weight: 850;
        margin: 0 0 16px;
    }

    .chat-shell {
        border: 1px solid var(--line);
        border-radius: 12px;
        background: #fafafd;
    }

    [data-testid="stChatMessage"] {
        background: transparent;
    }

    .stCaption {
        color: var(--muted) !important;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }

        .hero {
            padding: 28px 24px;
        }

        .hero h1 {
            font-size: 2rem;
        }

        .hero-orb {
            display: none;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "user_answers" not in st.session_state:
    st.session_state.user_answers = {}
if "submitted" not in st.session_state:
    st.session_state.submitted = False
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "topics_cache" not in st.session_state:
    st.session_state.topics_cache = []
if "document_uploaded" not in st.session_state:
    st.session_state.document_uploaded = False
if "recent_quizzes" not in st.session_state:
    st.session_state.recent_quizzes = []
if "nav_page" not in st.session_state:
    st.session_state.nav_page = "Create"


def fetch_chunk_topics():
    try:
        response = requests.get(f"{FASTAPI_URL}/topics", timeout=5)
        if response.status_code == 200:
            st.session_state.topics_cache = response.json().get("topics", [])
    except requests.RequestException:
        st.session_state.topics_cache = []


def format_focus_option(topic):
    if topic.startswith("Pages ") and ":" in topic:
        return topic.split(":", 1)[0]
    return topic


def send_chat_reply(prompt_text):
    try:
        history_payload = [
            {"role": message["role"], "content": message["content"]}
            for message in st.session_state.chat_history[:-1]
        ]
        response = requests.post(
            f"{FASTAPI_URL}/chat",
            json={"message": prompt_text, "history": history_payload},
            timeout=300,
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": data.get("reply", ""),
                }
            )
        else:
            st.session_state.chat_history.append(
                {"role": "assistant", "content": f"API error: {response.text}"}
            )
    except requests.RequestException as error:
        st.session_state.chat_history.append(
            {"role": "assistant", "content": f"Connection error: {error}"}
        )


def send_chat_message(prompt_text):
    st.session_state.chat_history.append({"role": "user", "content": prompt_text})
    send_chat_reply(prompt_text)


def render_typing_indicator():
    avatar, response = st.columns([0.42, 4.58])
    with avatar:
        st.markdown(
            '<div class="chat-assistant-avatar">AI</div>',
            unsafe_allow_html=True,
        )
    with response:
        st.markdown(
            '<div class="chat-typing" role="status" aria-label="Assistant is typing">'
            '<span></span><span></span><span></span></div>',
            unsafe_allow_html=True,
        )


with st.sidebar:
    st.markdown(
        '<div style="padding:8px 8px 18px;font-size:1.05rem;font-weight:800;color:#28243f;">'
        "Workspace</div>",
        unsafe_allow_html=True,
    )
    navigation_items = [
        ("Create", "✚   Create"),
        ("My quizzes", "▤   My quizzes"),
        ("AI tutor", "✦   AI tutor"),
        ("Results", "▥   Results"),
    ]
    for page_name, label in navigation_items:
        if st.button(
            label,
            key=f"nav_{page_name.lower().replace(' ', '_')}",
            type="primary" if st.session_state.nav_page == page_name else "secondary",
            use_container_width=True,
        ):
            st.session_state.nav_page = page_name
            st.rerun()


st.markdown(
    """
    <div class="topbar">
        <div class="brand"><span class="brand-mark">Q</span>QuizCraft</div>
        <div style="color:#8b909a;font-size:.82rem;font-weight:700;">Personal learning workspace</div>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_page = st.session_state.nav_page

st.markdown(
    """
    <section class="hero">
        <h1>Turn study material into progress.</h1>
        <p>Upload a PDF, choose your challenge level, and start practicing.</p>
        <div class="hero-orb"></div>
    </section>
    """,
    unsafe_allow_html=True,
)


if nav_page == "Create":
    left, right = st.columns([1.18, 0.82], gap="large")

    with left:
        with st.container(border=True):
            st.markdown(
                '<div class="section-kicker"><span class="step-num">1</span>Study material</div>',
                unsafe_allow_html=True,
            )
            uploaded_file = st.file_uploader(
                "Upload PDF",
                type=["pdf"],
                label_visibility="collapsed",
            )

            if uploaded_file:
                if st.button("Process document", use_container_width=True):
                    with st.spinner("Reading and indexing your document..."):
                        try:
                            response = requests.post(
                                f"{FASTAPI_URL}/upload-pdf",
                                files={
                                    "file": (
                                        uploaded_file.name,
                                        uploaded_file.getvalue(),
                                        "application/pdf",
                                    )
                                },
                                timeout=600,
                            )
                            if response.status_code == 200:
                                details = response.json()
                                st.session_state.document_uploaded = True
                                st.success(
                                    f"Indexed {details.get('filename', uploaded_file.name)} "
                                    f"· {details.get('total_pages', '?')} pages "
                                    f"· {details.get('total_chunks', '?')} sections"
                                )
                                fetch_chunk_topics()
                                st.rerun()
                            else:
                                st.error(f"Indexing failed: {response.text}")
                        except requests.RequestException as error:
                            st.error(f"Cannot reach FastAPI: {error}")

            st.markdown("<hr style='border:none;border-top:1px solid #edf0f4;margin:20px 0;'>", unsafe_allow_html=True)
            st.markdown(
                '<div class="section-kicker"><span class="step-num">2</span>Quiz setup</div>',
                unsafe_allow_html=True,
            )

            col1, col2 = st.columns(2)
            with col1:
                question_type = st.selectbox("Question type", ["MCQ", "Short Answer"])
            with col2:
                difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

            col3, col4 = st.columns(2)
            with col3:
                num_questions = st.selectbox("Questions", [3, 5, 10, 15], index=1)
            with col4:
                topics = (
                    st.session_state.topics_cache
                    if st.session_state.document_uploaded
                    else []
                )
                if topics:
                    topic_choice = st.selectbox(
                        "Focus",
                        topics + ["Custom topic"],
                        format_func=format_focus_option,
                    )
                    if topic_choice == "Custom topic":
                        topic_query = st.text_input("Custom topic", placeholder="e.g. Bayesian inference")
                    else:
                        topic_query = topic_choice
                else:
                    st.selectbox("Focus", [""], disabled=True)
                    topic_query = ""

            if st.button("Generate quiz", type="primary", use_container_width=True):
                if not topic_query or not topic_query.strip():
                    st.warning("Choose a topic or process a PDF before generating.")
                else:
                    with st.spinner("Building questions from your material..."):
                        try:
                            response = requests.post(
                                f"{FASTAPI_URL}/generate-quiz",
                                json={
                                    "topic": topic_query.strip(),
                                    "difficulty": difficulty,
                                    "num_questions": int(num_questions),
                                    "question_type": question_type,
                                },
                                timeout=600,
                            )
                            if response.status_code == 200:
                                st.session_state.quiz_data = response.json()
                                st.session_state.user_answers = {}
                                st.session_state.submitted = False
                                st.success("Your quiz is ready.")
                            else:
                                st.error(f"Quiz API error: {response.text}")
                        except requests.RequestException as error:
                            st.error(f"Connection error: {error}")

    with right:
        with st.container(border=True):
            st.markdown(
                '<div class="section-kicker"><span class="step-num">AI</span>Study tutor'
                '<span class="status-dot">● Online</span></div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div class="welcome-note"><strong>Ready when you are.</strong><br>'
                "Ask for an explanation, a summary, or extra practice.</div>",
                unsafe_allow_html=True,
            )

            quick1, quick2 = st.columns(2)
            with quick1:
                if st.button("Summarize", use_container_width=True):
                    send_chat_message("Summarize the main concepts in the uploaded document")
                    st.rerun()
            with quick2:
                if st.button("Practice", use_container_width=True):
                    send_chat_message("Give me 2 practice MCQs from the uploaded document")
                    st.rerun()

            chat_box = st.container(height=280)
            with chat_box:
                if not st.session_state.chat_history:
                    st.caption("Your conversation will appear here.")
                for message in st.session_state.chat_history[-8:]:
                    with st.chat_message(message["role"]):
                        st.markdown(message["content"])

            with st.form("tutor_form", clear_on_submit=True):
                prompt = st.text_input(
                    "Message",
                    placeholder="Ask about the material...",
                    label_visibility="collapsed",
                )
                sent = st.form_submit_button("Send", type="primary", use_container_width=True)
                if sent and prompt.strip():
                    send_chat_message(prompt.strip())
                    st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    taken = len(st.session_state.recent_quizzes)
    average = (
        round(sum(item["pct"] for item in st.session_state.recent_quizzes) / taken)
        if taken
        else 0
    )
    latest = (
        format_focus_option(st.session_state.recent_quizzes[-1]["topic"])
        if st.session_state.recent_quizzes
        else "No attempts yet"
    )

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(
            f'<div class="metric-card"><div class="label">Average score</div>'
            f'<div class="value">{average}%</div><div class="sub">Across completed quizzes</div></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="metric-card"><div class="label">Quizzes</div>'
            f'<div class="value">{taken}</div><div class="sub">Learning sessions completed</div></div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="metric-card"><div class="label">Latest topic</div>'
            f'<div class="value" style="font-size:1.05rem;line-height:1.3">{latest[:48]}</div>'
            f'<div class="sub">Most recent activity</div></div>',
            unsafe_allow_html=True,
        )


if nav_page in ["Create", "My quizzes"] and st.session_state.quiz_data:
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        quiz = st.session_state.quiz_data
        questions = quiz.get("questions", [])
        st.markdown(
            f'<div class="quiz-title">{format_focus_option(str(quiz.get("topic") or "Generated quiz"))} '
            f'<span style="color:#777; font-size:.85rem">· {quiz.get("difficulty", "Medium")}</span></div>',
            unsafe_allow_html=True,
        )

        if quiz.get("question_type") == "MCQ":
            with st.form("quiz_attempt"):
                for question in questions:
                    question_id = question.get("id")
                    st.markdown(f"**Question {question_id}**")
                    st.markdown(question.get("question", ""))

                    options = question.get("options", {})
                    labels = [f"{key}: {value}" for key, value in options.items()]
                    selected = st.radio(
                        f"Answer {question_id}",
                        options=labels,
                        index=None,
                        key=f"question_{question_id}",
                        label_visibility="collapsed",
                    )
                    if selected:
                        st.session_state.user_answers[question_id] = selected.split(":", 1)[0].strip()
                    st.markdown("<hr style='border:none;border-top:1px solid #edf0f4;'>", unsafe_allow_html=True)

                submitted = st.form_submit_button("Submit answers", type="primary")
                if submitted:
                    unanswered = [
                        question.get("id")
                        for question in questions
                        if question.get("id") not in st.session_state.user_answers
                    ]
                    if unanswered:
                        st.warning(f"Please answer questions: {', '.join(map(str, unanswered))}")
                    else:
                        st.session_state.submitted = True
                        correct = sum(
                            1
                            for question in questions
                            if st.session_state.user_answers.get(question.get("id"))
                            == question.get("correct_answer")
                        )
                        pct = round((correct / len(questions)) * 100) if questions else 0
                        st.session_state.recent_quizzes.append(
                            {
                                "topic": quiz.get("topic", "Quiz"),
                                "count": len(questions),
                                "pct": pct,
                                "date": datetime.date.today().strftime("%b %d, %Y"),
                            }
                        )

            if st.session_state.submitted:
                correct_count = sum(
                    1
                    for question in questions
                    if st.session_state.user_answers.get(question.get("id"))
                    == question.get("correct_answer")
                )
                score = round((correct_count / len(questions)) * 100) if questions else 0
                st.metric("Score", f"{correct_count}/{len(questions)}", f"{score}%")

                for question in questions:
                    question_id = question.get("id")
                    user_answer = st.session_state.user_answers.get(question_id)
                    correct_answer = question.get("correct_answer")
                    if user_answer == correct_answer:
                        st.success(
                            f"Q{question_id} — Correct ({user_answer})"
                        )
                    else:
                        st.error(
                            f"Q{question_id} — Your answer: {user_answer or 'None'} "
                            f"· Correct answer: {correct_answer}"
                        )
                    st.info(question.get("explanation", ""))
        else:
            for idx, question in enumerate(questions, start=1):
                q_id = question.get("id", idx)
                q_text = question.get("question", "")
                st.markdown(f"**Question {idx}**")
                st.markdown(q_text)

                user_short = st.text_area(
                    f"Your answer for Question {idx}",
                    key=f"short_ans_{idx}",
                    height=95,
                    placeholder="Write your answer here...",
                )

                if st.button(f"Evaluate Question {idx}", key=f"eval_btn_{idx}", type="primary"):
                    if not user_short or not user_short.strip():
                        st.warning("Please type an answer before clicking Evaluate.")
                    else:
                        with st.spinner("Evaluating your answer..."):
                            try:
                                response = requests.post(
                                    f"{FASTAPI_URL}/evaluate-answer",
                                    json={
                                        "question": q_text,
                                        "user_answer": user_short.strip(),
                                        "topic": quiz.get("topic", ""),
                                        "key_points_expected": question.get("key_points_expected", []),
                                    },
                                    timeout=120,
                                )
                                if response.status_code == 200:
                                    st.session_state[f"eval_res_{idx}"] = response.json()
                                else:
                                    st.error(f"Evaluation error ({response.status_code}): {response.text}")
                            except requests.RequestException as error:
                                st.error(f"Connection error: {error}")

                ev = st.session_state.get(f"eval_res_{idx}")
                if ev:
                    st.success(
                        f"Score: {ev.get('score', 0)}/{ev.get('max_score', 10)} · {ev.get('verdict', 'Evaluated')}"
                    )
                    if ev.get("feedback"):
                        st.write(ev["feedback"])
                    if ev.get("strengths"):
                        st.markdown("**Strengths:**")
                        for item in ev["strengths"]:
                            st.markdown(f"- {item}")
                    if ev.get("missing_points"):
                        st.markdown("**Missing points:**")
                        for item in ev["missing_points"]:
                            st.markdown(f"- {item}")

                st.markdown("<hr style='border:none;border-top:1px solid #edf0f4;'>", unsafe_allow_html=True)

elif nav_page == "AI tutor":
    with st.container(border=True):
        header, clear = st.columns([5, 1])
        with header:
            st.markdown(
                '<div class="section-kicker"><span class="step-num">AI</span>Study assistant</div>',
                unsafe_allow_html=True,
            )
        with clear:
            if st.button("Clear chat", use_container_width=True):
                st.session_state.chat_history = []
                st.rerun()

        for message in st.session_state.chat_history:
            if message["role"] == "user":
                spacer, bubble = st.columns([1.2, 4])
                with bubble:
                    safe_content = html.escape(message["content"])
                    st.markdown(
                        f'<div class="chat-user-row"><div class="chat-user-bubble">'
                        f'{safe_content}</div></div>',
                        unsafe_allow_html=True,
                    )
            else:
                avatar, response = st.columns([0.42, 4.58])
                with avatar:
                    st.markdown(
                        '<div class="chat-assistant-avatar">AI</div>',
                        unsafe_allow_html=True,
                    )
                with response:
                    with st.container(border=True):
                        st.markdown(message["content"])

        pending_prompt = st.session_state.get("pending_chat_prompt")
        if pending_prompt:
            render_typing_indicator()

        prompt = st.chat_input("Ask about your document...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            st.session_state.pending_chat_prompt = prompt
            st.rerun()
        if pending_prompt:
            send_chat_reply(pending_prompt)
            del st.session_state.pending_chat_prompt
            st.rerun()


elif nav_page == "Results":
    with st.container(border=True):
        st.markdown(
            '<div class="section-kicker"><span class="step-num">R</span>Quiz history</div>',
            unsafe_allow_html=True,
        )
        if st.session_state.recent_quizzes:
            for index, result in enumerate(reversed(st.session_state.recent_quizzes), start=1):
                c1, c2, c3 = st.columns([4, 2, 2])
                with c1:
                    st.markdown(f"**{format_focus_option(result['topic'])}**")
                with c2:
                    st.markdown(f"{result['count']} questions")
                with c3:
                    st.markdown(f"{result['pct']}% · {result['date']}")
                st.markdown("<hr style='border:none;border-top:1px solid #edf0f4;'>", unsafe_allow_html=True)
        else:
            st.info("No completed quizzes yet. Generate one from the Create page.")