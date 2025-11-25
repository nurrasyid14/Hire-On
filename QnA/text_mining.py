# QnA/text_mining.py
import re
from collections import Counter
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from transformers import pipeline
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import streamlit as st

# ----------------------
# MODEL LOADER (cached)
# ----------------------
@st.cache_resource
def _load_models():
    """
    Loads heavy models once per Streamlit session.
    Returns: (stemmer, sentiment_pipeline, embedding_model)
    """
    # Sastrawi
    factory = StemmerFactory()
    stemmer = factory.create_stemmer()

    # Sentiment model (indonesian-roberta)
    try:
        sentiment_pipe = pipeline(
            "sentiment-analysis",
            model="w11wo/indonesian-roberta-base-sentiment-classifier",
            truncation=True,
            max_length=512
        )
    except Exception:
        # Fallback to a generic sentiment pipeline if model not available.
        sentiment_pipe = pipeline("sentiment-analysis")

    # Sentence-BERT multilingual embeddings
    embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    return stemmer, sentiment_pipe, embedder


def get_models():
    """Helper to access cached models (lazy load)."""
    return _load_models()


# ----------------------
# STOPWORDS (small base; extend as needed)
# ----------------------
_INDONESIAN_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "pada", "adalah", "atau", "untuk", "dengan",
    "ini", "itu", "sebagai", "oleh", "karena", "agar", "juga", "saya", "kamu", "dia"
}

# ----------------------
# SENTIMENT
# ----------------------
def get_sentiment_score(text: str) -> float:
    """
    Returns sentiment score in range [-1.0, +1.0].
    Uses the cached sentiment pipeline. If label is POSITIVE -> +score,
    NEGATIVE -> -score, else 0 for neutral.
    """
    if not text or not text.strip():
        return 0.0

    stemmer, sentiment_pipe, embedder = get_models()
    try:
        res = sentiment_pipe(text[:512])[0]
        label = res.get("label", "").lower()
        score = float(res.get("score", 0.0))
        if "positive" in label:
            return min(1.0, max(-1.0, score))
        if "negative" in label:
            return -min(1.0, max(-1.0, score))
        # Some models use neutral or mixed labels
        return 0.0
    except Exception as e:
        # graceful fallback
        print("Sentiment error:", e)
        return 0.0

# ----------------------
# RELEVANCE (COSINE SIMILARITY)
# ----------------------
def get_relevance_score(answer: str, context_or_question: str) -> float:
    """
    Returns relevance score scaled to [0.0, 1.0].
    Uses SentenceTransformer embeddings + cosine similarity.
    """
    if not answer or not context_or_question:
        return 0.0

    stemmer, sentiment_pipe, embedder = get_models()
    try:
        emb = embedder.encode([answer, context_or_question], convert_to_numpy=True)
        sim = cosine_similarity([emb[0]], [emb[1]])[0][0]  # in [-1,1]
        # Map from [-1,1] to [0,1]
        mapped = (float(sim) + 1.0) / 2.0
        # Clip to [0,1]
        return max(0.0, min(1.0, mapped))
    except Exception as e:
        print("Relevance error:", e)
        return 0.0

# ----------------------
# KEYWORD EXTRACTION (Sastrawi + stopwords)
# ----------------------
def extract_top_keywords(text_list, top_n=3):
    """
    Given a list of strings (answers), returns top_n (stemmed_word, freq).
    Filters out a small stopword set and words of length <= 3.
    """
    if not text_list:
        return []

    stemmer, _, _ = get_models()
    joined = " ".join(text_list).lower()
    # remove punctuation
    cleaned = re.sub(r"[^\w\s]", " ", joined)
    tokens = cleaned.split()

    processed = []
    for w in tokens:
        if len(w) <= 3:
            continue
        if w in _INDONESIAN_STOPWORDS:
            continue
        try:
            stemmed = stemmer.stem(w)
            if stemmed and len(stemmed) > 2 and stemmed not in _INDONESIAN_STOPWORDS:
                processed.append(stemmed)
        except Exception:
            # fallback: use raw token
            processed.append(w)

    counts = Counter(processed)
    return counts.most_common(top_n)

# ----------------------
# BERTopic placeholders (to be implemented when you give dataset)
# ----------------------
def fit_bertopic_model(documents, **kwargs):
    """
    Placeholder for fitting BERTopic. Returns model (or None if not run).
    We'll wire this when you provide corpus / training step.
    """
    # from bertopic import BERTopic
    # model = BERTopic(**kwargs)
    # topics, probs = model.fit_transform(documents)
    # return model, topics, probs
    return None

__all__ = [
    "get_models",
    "get_sentiment_score",
    "get_relevance_score",
    "extract_top_keywords",
    "fit_bertopic_model",
]
