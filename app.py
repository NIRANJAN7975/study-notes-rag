import streamlit as st
from rag import MODEL, SUPPORTED, answer, extract

st.set_page_config(page_title="Study Notes RAG", page_icon="📚", layout="centered")
st.title("Study Notes RAG")
st.write("Ask questions about your notes and check the passages behind each answer.")
st.caption(f"Local model: {MODEL} through Ollama. No cloud API key. Uploaded notes are kept in session memory.")
with st.sidebar:
    st.header("Study material")
    demo = st.checkbox("Include sample notes", value=True)
    files = st.file_uploader("Add up to 5 notes (5 MB each)", type=SUPPORTED, accept_multiple_files=True)
    st.caption("Text-based PDF, Word DOCX, legacy DOC (requires Antiword), UTF-8 TXT, Markdown and CSV.")
sample = """
Active recall means trying to remember an idea without looking at your notes.
Spaced repetition spreads reviews over time. Flashcards are one way to combine it
with active recall. A sample schedule is one day, three days, and seven days after
learning. Interleaving means alternating related types of problems during practice.
"""
passages = extract("Sample study notes.txt", sample.encode()) if demo else []
if len(files) > 5:
    st.error("Choose five files or fewer.")
    st.stop()
for item in files:
    try:
        passages.extend(extract(item.name, item.getvalue()))
    except ValueError as exc:
        st.warning(f"{item.name}: {exc}")
if not passages:
    st.info("Upload readable notes or turn on the sample notes.")
    st.stop()
with st.form("question"):
    question = st.text_input("Your question", placeholder="What is spaced repetition?", max_chars=500)
    submitted = st.form_submit_button("Ask", type="primary")
if submitted:
    if not question.strip():
        st.warning("Enter a question first.")
    else:
        with st.spinner("Looking through your notes…"):
            result, citations, mode = answer(question, passages)
        st.subheader("Answer" if mode == "generated" else "Result")
        st.text(result)
        if citations:
            st.subheader("Sources" if mode == "generated" else "Retrieved excerpts")
            for index, passage in citations:
                with st.expander(f"[{index}] {passage.filename} · {passage.location}", expanded=True):
                    st.text(passage.text)
