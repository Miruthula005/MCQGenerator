import streamlit as st
import spacy
import random
from PyPDF2 import PdfReader

nlp = spacy.load("en_core_web_sm")

def extract_text_from_pdf(uploaded_file):
    text = ""
    reader = PdfReader(uploaded_file)
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content
    return text

def generate_mcqs(text, requested=5):
    if not text:
        return []

    doc = nlp(text)
    sentences = [sent.text.strip() for sent in doc.sents if len(sent.text.strip().split()) >= 6]
    keywords = set()
    for ent in doc.ents:
        if ent.label_ in ("PERSON", "ORG", "GPE", "EVENT", "PRODUCT", "WORK_OF_ART"):
            keywords.add(ent.text.strip())
    for chunk in doc.noun_chunks:
        if 1 <= len(chunk.text.split()) <= 3 and chunk.root.pos_ != "PRON":
            keywords.add(chunk.text.strip())
    mcqs = []
    used_sentences = set()
    for sentence in sentences:
        if sentence in used_sentences:
            continue

        used_sentences.add(sentence)
        target_words = [word for word in keywords if word in sentence and len(word.split()) <= 3]
        if not target_words:
            continue

        subject = sorted(target_words, key=lambda w: -len(w))[0]
        if sentence.count(subject) != 1:
            continue

        question_stem = sentence.replace(subject, "______", 1)
        distractors = list(keywords - {subject})

        while len(distractors) < 3:
            distractors.append("[Distractor]")

        answer_choices = [subject] + random.sample(distractors, 3)
        random.shuffle(answer_choices)
        correct_letter = chr(65 + answer_choices.index(subject))

        mcqs.append((question_stem.strip(), answer_choices, correct_letter))
        if len(mcqs) >= requested:
            break

    return mcqs

st.set_page_config(page_title="MCQ Generator", layout="wide")

st.markdown("""
    <style>
    .stApp {
        background-color: #0d1117;
        color: white;
        font-family: 'Segoe UI', sans-serif;
    }
    .title {
        font-size: 32px;
        font-weight: 700;
        color: white;
        margin-bottom: 15px;
    }
    .question-box {
        background-color: #161b22;
        color: white;
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 20px;
        border-left: 4px solid #3a3f44;
        box-shadow: 0 4px 6px rgba(255,255,255,0.05);
    }
    input, textarea, .stTextInput > div > div > input {
        color: white !important;
        background-color: #22272e !important;
        border-color: #30363d !important;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown("<div class='title'>🧠 MCQ Generator (Dark Mode)</div>", unsafe_allow_html=True)
st.write("Upload a PDF or paste text below to generate fill-in-the-blank questions.")

text_input = st.text_area("Enter a paragraph:", height=200)
uploaded_file = st.file_uploader("Or upload a PDF file:", type=["pdf"])
requested = st.number_input("How many MCQs do you want?", min_value=1, max_value=50, value=5)

if st.button("Generate MCQs"):
    if not text_input and not uploaded_file:
        st.warning("❗ Please enter some text or upload a PDF file.")
    else:
        text = text_input
        if uploaded_file:
            text = extract_text_from_pdf(uploaded_file)

        mcqs = generate_mcqs(text, requested)

        if not mcqs:
            st.warning("⚠️ Could not generate any MCQs. Try with more detailed input.")
        elif len(mcqs) < requested:
            st.info(f"Only {len(mcqs)} meaningful MCQs could be generated.")

        for idx, (q, options, ans) in enumerate(mcqs, 1):
            st.markdown(f"<div class='question-box'><b>Q{idx}:</b> {q}", unsafe_allow_html=True)
            for i, opt in enumerate(options):
                st.markdown(f"- {chr(65+i)}) {opt}")
            st.markdown(f"✅ <b>Correct Answer:</b> {ans}</div>", unsafe_allow_html=True)
