"""
screener/ml_engine.py — Machine Learning Engine
-------------------------------------------------
WHY TF-IDF + COSINE SIMILARITY?
  This is the heart of the project. We need to measure how "relevant"
  a resume is to a job description — WITHOUT any labelled training data.

  TF-IDF (Term Frequency–Inverse Document Frequency) is a classical
  NLP technique used in:
    - Google's original search engine (1998)
    - Spam filters
    - Document recommendation systems

  HOW IT WORKS:
    1. TF (Term Frequency): Words that appear often in THIS document get
       a higher weight. If "Python" appears 5 times in a resume, it's important.
    2. IDF (Inverse Document Frequency): Words that appear in EVERY document
       get downweighted (like "the", "and", "is"). Words rare across documents
       but present in this one are meaningful.
    3. Result: Each document becomes a vector of numbers, one per unique word.

  COSINE SIMILARITY:
    Measures the angle between two TF-IDF vectors.
    Score of 1.0 = identical direction = very similar content.
    Score of 0.0 = perpendicular = completely unrelated.

WHY NOT LOGISTIC REGRESSION / DECISION TREE?
  Those need labelled training data (1000s of resume→job "good fit"/"bad fit"
  pairs). We don't have that. TF-IDF + cosine similarity is UNSUPERVISED —
  it compares documents mathematically, no labels needed.

WHY joblib?
  joblib.dump() saves the trained TF-IDF vectorizer to disk as a .pkl file.
  joblib.load() reloads it in under a millisecond.
  Without this, we'd retrain the vectorizer on every single request (slow).
"""

import re
import io
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# PDF / DOCX parsing
import pdfplumber
from docx import Document

# Path where the trained vectorizer is saved between requests
VECTORIZER_PATH = os.path.join(os.path.dirname(__file__), 'tfidf_vectorizer.pkl')


# ── TEXT EXTRACTION ─────────────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    pdfplumber reads PDF page-by-page and extracts text preserving reading order.
    We join pages with newlines to keep paragraph context intact.
    """
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    """
    python-docx walks through every paragraph in document order.
    We skip empty paragraphs (whitespace-only) to keep the text clean.
    """
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Router — picks the right extractor based on file extension."""
    name = filename.lower()
    if name.endswith('.pdf'):
        return extract_text_from_pdf(file_bytes)
    elif name.endswith(('.docx', '.doc')):
        return extract_text_from_docx(file_bytes)
    elif name.endswith('.txt'):
        return file_bytes.decode('utf-8', errors='ignore')
    else:
        raise ValueError(f"Unsupported file type: {filename}")


# ── TEXT PREPROCESSING ──────────────────────────────────────────────────────────

def preprocess(text: str) -> str:
    """
    WHY PREPROCESS?
      Raw resume text has headers, bullet symbols, page numbers, email addresses —
      noise that confuses TF-IDF. We clean it so the vectorizer focuses on
      meaningful words.

    STEPS:
      1. Lowercase — "Python" and "python" should be the same word
      2. Remove emails/URLs — not relevant for semantic matching
      3. Remove non-alphabetic characters — punctuation, numbers, symbols
      4. Collapse multiple spaces
    """
    text = text.lower()
    text = re.sub(r'\S+@\S+', '', text)               # remove emails
    text = re.sub(r'http\S+|www\.\S+', '', text)      # remove URLs
    text = re.sub(r'[^a-z\s]', ' ', text)             # keep only letters
    text = re.sub(r'\s+', ' ', text).strip()          # collapse whitespace
    return text


# ── TF-IDF VECTORIZER ───────────────────────────────────────────────────────────

def get_vectorizer(corpus: list[str]) -> TfidfVectorizer:
    """
    WHY FIT ON BOTH DOCUMENTS?
      TF-IDF needs to know all the words across all documents to compute
      the IDF (Inverse Document Frequency) part. So we fit on [jd + resume].

    PARAMETERS EXPLAINED:
      - stop_words='english' : Removes common words (the, is, of, and...)
                               that carry no meaning for matching
      - ngram_range=(1, 2)   : Considers single words AND two-word phrases
                               e.g. "machine learning" as one unit, not two
                               This massively improves matching quality
      - max_features=5000    : Keeps only the 5000 most important terms,
                               ignoring very rare words that are noise
      - sublinear_tf=True    : Uses log(TF) instead of raw TF
                               Prevents a word appearing 100× from being
                               100× more important than one appearing 10×
    """
    vectorizer = TfidfVectorizer(
        stop_words='english',
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
    )
    vectorizer.fit(corpus)

    # Save to disk so we can reload it without retraining
    joblib.dump(vectorizer, VECTORIZER_PATH)
    return vectorizer


# ── CORE SCORING ────────────────────────────────────────────────────────────────

def compute_tfidf_score(resume_text: str, jd_text: str) -> float:
    """
    Converts both texts to TF-IDF vectors and computes cosine similarity.

    Returns: float between 0 and 100 (percentage match score)

    WHY FIT ON [jd, resume] TOGETHER?
      The IDF computation needs to see both documents at once to decide
      which words are "rare" (high IDF) vs "common" (low IDF).
    """
    resume_clean = preprocess(resume_text)
    jd_clean     = preprocess(jd_text)

    corpus = [jd_clean, resume_clean]
    vectorizer = get_vectorizer(corpus)

    # Transform both texts into TF-IDF vectors
    tfidf_matrix = vectorizer.transform(corpus)

    # cosine_similarity returns a 2×2 matrix; [0][1] is JD vs Resume similarity
    score = cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])[0][0]

    return round(float(score) * 100, 1)


# ── KEYWORD ANALYSIS ────────────────────────────────────────────────────────────

SKILLS_DB = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go",
    "Ruby", "PHP", "Swift", "Kotlin", "R", "Scala",
    "React", "Angular", "Vue", "Node.js", "Django", "Flask", "FastAPI",
    "HTML", "CSS", "REST API", "GraphQL", "Bootstrap",
    "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch",
    "Pandas", "NumPy", "Scikit-learn", "SQL", "MongoDB", "PostgreSQL",
    "MySQL", "SQLite", "Power BI", "Tableau", "Excel",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "CI/CD", "Git",
    "Linux", "Agile", "Scrum", "Leadership", "Communication",
    "Problem Solving", "Project Management", "Data Analysis",
]


def extract_skills(text: str) -> list[str]:
    text_lower = text.lower()
    return [s for s in SKILLS_DB if s.lower() in text_lower]


def extract_jd_keywords(jd_text: str) -> list[str]:
    """
    Extracts meaningful content words from the job description.
    These become the "checklist" we use to show keyword gaps per resume.
    """
    stop = {
        "and","or","the","a","an","in","on","at","to","for","of","with",
        "is","are","was","we","you","our","will","be","have","has","this",
        "that","from","as","by","not","but","if","your","their","its",
        "about","into","than","can","should","must","may","would","could",
        "who","what","when","where","how","all","any","each","they","them",
    }
    words = re.findall(r'\b[a-zA-Z+#\.]{3,}\b', jd_text)
    unique = list({w for w in words if w.lower() not in stop})
    unique.sort(key=len, reverse=True)
    return unique[:25]


def keyword_gap_analysis(resume_text: str, jd_keywords: list[str]) -> dict:
    resume_lower = resume_text.lower()
    found   = [k for k in jd_keywords if k.lower() in resume_lower]
    missing = [k for k in jd_keywords if k.lower() not in resume_lower]
    rate    = round(len(found) / len(jd_keywords) * 100, 1) if jd_keywords else 0
    return {'found': found, 'missing': missing, 'rate': rate}


# ── EXTRACTION HELPERS ──────────────────────────────────────────────────────────

def extract_email(text: str) -> str:
    m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', text)
    return m.group(0) if m else 'Not found'


def extract_phone(text: str) -> str:
    m = re.search(r'(\+?\d{1,3}[\s\-]?)?(\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{4})', text)
    return m.group(0).strip() if m else 'Not found'


def extract_experience(text: str) -> str:
    matches = re.findall(r'(\d+)\+?\s*(years?|yrs?)', text, re.IGNORECASE)
    if matches:
        return f"{max(int(m[0]) for m in matches)} years"
    return 'Not specified'


# ── MAIN ANALYSIS FUNCTION ──────────────────────────────────────────────────────

def analyse_resume(file_bytes: bytes, filename: str, job_description: str) -> dict:
    """
    MAIN FUNCTION — called by views.py for each uploaded resume file.

    FINAL SCORE FORMULA:
      70% TF-IDF cosine similarity  +  30% keyword coverage
      
      WHY 70/30 split?
        TF-IDF captures MEANING (synonyms, context).
        Keywords capture SPECIFIC TERMS a recruiter cares about.
        Both matter, but semantic meaning is harder to fake, so it weighs more.

    SCORE → LABEL MAPPING:
      ≥75 → Strong Match (worth fast-tracking)
      ≥50 → Good Match  (worth interviewing)
      ≥30 → Partial Match (missing some key skills)
      <30 → Weak Match  (poor fit)
    """
    raw_text   = extract_text(file_bytes, filename)
    tfidf_score = compute_tfidf_score(raw_text, job_description)

    jd_keywords  = extract_jd_keywords(job_description)
    kw_data      = keyword_gap_analysis(raw_text, jd_keywords)
    kw_score     = kw_data['rate']

    final_score  = round((tfidf_score * 0.7) + (kw_score * 0.3), 1)

    if final_score >= 75:
        label = 'Strong Match'
    elif final_score >= 50:
        label = 'Good Match'
    elif final_score >= 30:
        label = 'Partial Match'
    else:
        label = 'Weak Match'

    return {
        'filename'         : filename,
        'raw_text'         : raw_text,
        'email'            : extract_email(raw_text),
        'phone'            : extract_phone(raw_text),
        'experience'       : extract_experience(raw_text),
        'skills_found'     : extract_skills(raw_text),
        'ai_score'         : tfidf_score,
        'keyword_score'    : kw_score,
        'final_score'      : final_score,
        'match_label'      : label,
        'keywords_found'   : kw_data['found'],
        'keywords_missing' : kw_data['missing'],
    }