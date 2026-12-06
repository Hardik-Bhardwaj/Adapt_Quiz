import streamlit as st
from pdf_reader import extract_pdf_text
from quiz_engine import generate_quiz, build_results, generate_followup_quiz, make_recommendation

st.set_page_config(page_title="AdaptQuiz", page_icon="🧠", layout="wide")

# Consistent, readable styling: no white-on-white metric cards or oversized blank panels.
st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #10131b; }
[data-testid="stHeader"] { background: rgba(16,19,27,0.92); }
.block-container { max-width: 1120px; padding-top: 1.4rem; padding-bottom: 2rem; }
h1, h2, h3, p, label, .stMarkdown { color: #edf1f7; }
[data-testid="stMetric"] {
    background: #1b2230 !important; border: 1px solid #30394b;
    border-radius: 14px; padding: 14px 18px;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
[data-testid="stMetricValue"], [data-testid="stMetricValue"] *,
[data-testid="stMetricDelta"] { color: #edf1f7 !important; }
[data-testid="stMetricLabel"] { opacity: .82; }
div[data-testid="stExpander"] { border: 1px solid #30394b; border-radius: 12px; }
.stButton > button, .stDownloadButton > button {
    border-radius: 10px; min-height: 2.6rem; font-weight: 650;
}
div.stButton > button[kind="primary"] { background: #7c5cff; border-color: #7c5cff; }
div.stButton > button[kind="primary"]:hover { background: #6848ed; border-color: #6848ed; }
[data-testid="stFileUploader"] { background: #1b2230; border: 1px dashed #58647a; border-radius: 14px; padding: 12px; }
.adapt-card { background: #1b2230; border: 1px solid #30394b; border-radius: 16px; padding: 18px; }
.adapt-muted { color: #aab4c5; font-size: .92rem; }
.question-card { background: #1b2230; border: 1px solid #30394b; border-radius: 14px; padding: 16px 18px; margin: 8px 0 14px; }
</style>
""", unsafe_allow_html=True)

DEFAULTS = {
    "doc_text": "", "doc_name": "", "quiz1": [], "result1": None,
    "quiz2": [], "result2": None, "last_error": ""
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def reset_learning_state():
    st.session_state.quiz1 = []
    st.session_state.result1 = None
    st.session_state.quiz2 = []
    st.session_state.result2 = None

def show_quiz(quiz, result_key, form_key):
    if not quiz:
        st.info("No quiz is ready yet. Upload a PDF and generate a quiz first.")
        return

    st.caption(f"{len(quiz)} questions · Select one option for each question. Answers are not revealed until submission.")
    with st.form(form_key):
        chosen_answers = {}
        for idx, question in enumerate(quiz):
            st.markdown(f'<div class="question-card"><strong>Question {idx + 1}</strong><br>{question["question"]}<br><span class="adapt-muted">Topic: {question["topic"]}</span></div>', unsafe_allow_html=True)
            # Options are displayed as neutral, unmarked radio choices. No answer key is exposed.
            chosen_answers[idx] = st.radio(
                f"Your answer for question {idx + 1}",
                question["options"],
                key=f"{form_key}_choice_{idx}",
                index=None,
                label_visibility="collapsed",
            )
        submitted = st.form_submit_button("Submit answers", type="primary", use_container_width=True)

    if submitted:
        unanswered = [i + 1 for i, answer in chosen_answers.items() if answer is None]
        if unanswered:
            st.warning("Please answer every question before submitting. Unanswered: " + ", ".join(map(str, unanswered)))
        else:
            st.session_state[result_key] = build_results(quiz, chosen_answers)
            st.rerun()

def show_results(result, heading="Quiz result"):
    st.subheader(heading)
    c1, c2, c3 = st.columns(3)
    c1.metric("Score", f'{result["score"]}/{result["total"]}')
    c2.metric("Accuracy", f'{result["percentage"]}%')
    c3.metric("Topics to revisit", len(result["weak_topics"]))
    st.progress(result["percentage"] / 100)
    st.markdown("### Answer review")
    for idx, item in enumerate(result["details"], 1):
        status = "Correct" if item["correct_flag"] else "Incorrect"
        with st.expander(f"Q{idx}. {status} — {item['question']}", expanded=False):
            st.write(f'**Your choice:** {item["selected"]}')
            st.write(f'**Correct answer:** {item["correct"]}')
            st.write(f'**Why:** {item["explanation"]}')
    if result["weak_topics"]:
        st.warning("Review these topics: " + ", ".join(result["weak_topics"]))
    else:
        st.success("Excellent — all answers were correct.")

# Sidebar
with st.sidebar:
    st.title("🧠 AdaptQuiz")
    st.caption("Personalised study practice")
    page = st.radio("NAVIGATION", ["Home", "Upload material", "Diagnostic quiz", "Performance", "Adaptive quiz", "Learning progress"])
    st.divider()
    st.caption("Local edition · No API key")

st.title("🧠 AdaptQuiz")
st.caption("Turn your study notes into practice questions, identify gaps, and practise again.")

if page == "Home":
    st.subheader("Your learning workspace")
    a, b, c = st.columns(3)
    a.metric("Study material", "Loaded" if st.session_state.doc_text else "Not loaded")
    b.metric("Diagnostic", "Done" if st.session_state.result1 else "Not started")
    c.metric("Adaptive round", "Done" if st.session_state.result2 else "Not started")
    st.markdown("### How it works")
    steps = st.columns(4)
    for col, number, title, desc in [
        (steps[0], "01", "Upload", "Add your PDF notes."),
        (steps[1], "02", "Diagnose", "Take your first quiz."),
        (steps[2], "03", "Adapt", "Focus on missed topics."),
        (steps[3], "04", "Improve", "Compare both rounds."),
    ]:
        with col:
            st.markdown(f'<div class="adapt-card"><div class="adapt-muted">{number}</div><h3>{title}</h3><div class="adapt-muted">{desc}</div></div>', unsafe_allow_html=True)
    st.info("This version works offline using rule-based question generation. It does not call an online LLM.")
    if st.session_state.doc_name:
        st.success(f"Current material: {st.session_state.doc_name}")

elif page == "Upload material":
    st.subheader("Upload your study material")
    st.write("Choose a text-based PDF. Scanned/image-only PDFs need OCR and are not supported in this edition.")
    uploaded = st.file_uploader("Select PDF file", type=["pdf"])
    if uploaded:
        if st.button("Read PDF", type="primary"):
            try:
                text = extract_pdf_text(uploaded.getvalue())
                if len(text.strip()) < 150:
                    st.error("Very little selectable text was found. This may be a scanned PDF.")
                else:
                    st.session_state.doc_text = text
                    st.session_state.doc_name = uploaded.name
                    reset_learning_state()
                    st.success(f"Imported {uploaded.name} — {len(text):,} characters.")
            except Exception as exc:
                st.error(f"PDF could not be read: {exc}")
    if st.session_state.doc_text:
        st.markdown(f'<div class="adapt-card"><strong>Loaded file</strong><br>{st.session_state.doc_name}<br><span class="adapt-muted">{len(st.session_state.doc_text):,} characters extracted</span></div>', unsafe_allow_html=True)
        with st.expander("Preview extracted text"):
            st.text(st.session_state.doc_text[:4500])
        count = st.slider("Questions in diagnostic quiz", min_value=5, max_value=15, value=8)
        if st.button("Generate diagnostic quiz", type="primary"):
            try:
                quiz = generate_quiz(st.session_state.doc_text, count)
                st.session_state.quiz1 = quiz
                st.session_state.result1 = None
                st.session_state.quiz2 = []
                st.session_state.result2 = None
                st.success(f"Created {len(quiz)} questions. Open Diagnostic quiz in the sidebar.")
            except Exception as exc:
                st.error(f"Could not generate questions: {exc}")

elif page == "Diagnostic quiz":
    st.subheader("Round 1 · Diagnostic quiz")
    show_quiz(st.session_state.quiz1, "result1", "round1")
    if st.session_state.result1:
        show_results(st.session_state.result1, "Diagnostic results")

elif page == "Performance":
    st.subheader("Performance analysis")
    result = st.session_state.result1
    if not result:
        st.info("Complete the diagnostic quiz to see your performance.")
    else:
        x, y, z = st.columns(3)
        x.metric("Score", f'{result["score"]}/{result["total"]}')
        y.metric("Accuracy", f'{result["percentage"]}%')
        z.metric("Topics to revisit", len(result["weak_topics"]))
        st.markdown("### Topic breakdown")
        for row in result["topic_rows"]:
            st.write(f'**{row["Topic"]}** — {row["Correct"]}/{row["Questions"]} correct · {row["Accuracy"]}')
            st.progress(int(row["Accuracy"].rstrip("%")) / 100)
        show_results(result, "Detailed review")

elif page == "Adaptive quiz":
    st.subheader("Round 2 · Adaptive practice")
    if not st.session_state.result1:
        st.info("Complete the diagnostic quiz first. The next quiz will focus on topics where you lost marks.")
    else:
        if not st.session_state.quiz2:
            topics = st.session_state.result1["weak_topics"]
            st.write("Priority topics: " + (", ".join(topics) if topics else "You got everything right — this round will broaden practice across the material."))
            if st.button("Build my adaptive quiz", type="primary"):
                try:
                    st.session_state.quiz2 = generate_followup_quiz(st.session_state.doc_text, st.session_state.result1, st.session_state.quiz1)
                    st.session_state.result2 = None
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not build the adaptive quiz: {exc}")
        if st.session_state.quiz2:
            show_quiz(st.session_state.quiz2, "result2", "round2")
        if st.session_state.result2:
            show_results(st.session_state.result2, "Adaptive quiz results")

elif page == "Learning progress":
    st.subheader("Learning progress")
    r1, r2 = st.session_state.result1, st.session_state.result2
    if not r1:
        st.info("Complete Round 1 to begin tracking progress.")
    elif not r2:
        st.metric("Diagnostic score", f'{r1["percentage"]}%')
        st.info("Complete the adaptive quiz to compare both rounds.")
    else:
        delta = r2["percentage"] - r1["percentage"]
        x, y, z = st.columns(3)
        x.metric("Round 1", f'{r1["percentage"]}%')
        y.metric("Round 2", f'{r2["percentage"]}%')
        z.metric("Change", f'{delta:+d} percentage points')
        st.bar_chart({"Accuracy": {"Round 1": r1["percentage"], "Round 2": r2["percentage"]}})
        st.markdown("### Your next step")
        st.write(make_recommendation(r1, r2))
        st.caption("A higher follow-up score is a useful practice signal, not proof of long-term retention.")
