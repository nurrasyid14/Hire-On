# evaluation/analyser.py

"""
Analyser module
---------------
Lightweight text analytics compatible with text_mining.py

- clarity scoring
- relevance scoring
- frequent words
- semantic similarity placeholder
"""

import re
from collections import Counter
from typing import List, Dict
from QnA.text_mining import get_relevance_score, get_models

# Minimal stopword list
STOPWORDS = {
    "dan", "yang", "di", "ke", "dari", "untuk", "pada", "dengan",
    "ini", "itu", "saya", "anda", "kami", "kita", "sebagai", "adalah",
    "oleh", "atau", "tetapi", "juga", "dalam", "tidak",
}

# -------------------------------------------------------
# Helper: tokenize + lowercase
# -------------------------------------------------------
def tokenize(text: str, stem: bool = False) -> List[str]:
    """
    Simple tokenization: lowercase, split on non-word chars.
    Optionally apply stemming using Sastrawi stemmer.
    """
    if not text:
        return []

    text = text.lower()
    tokens = re.findall(r"\b\w+\b", text)  # only word chars
    if stem:
        stemmer, _, _ = get_models()
        tokens = [stemmer.stem(t) for t in tokens]
    return tokens


# -------------------------------------------------------
# 1. Clarity scoring
# -------------------------------------------------------
def clarity_score(text: str) -> float:
    """
    Measures clarity based on:
    - length (ideal 8–40 tokens)
    - fraction of stopwords
    - proportion of special characters
    Returns score ∈ [0,1]
    """
    tokens = tokenize(text)
    n = len(tokens)
    if n == 0:
        return 0.0

    # Length score
    length_score = min(max((min(n, 40) - 8) / (40 - 8), 0), 1)

    # Stopword fraction penalty
    stop_frac = sum(1 for t in tokens if t in STOPWORDS) / n
    stop_penalty = 1 - stop_frac

    # Special characters fraction
    special_chars = sum(1 for c in text if not c.isalnum() and not c.isspace())
    special_penalty = 1 - special_chars / max(len(text), 1)

    # Weighted average
    score = 0.5 * length_score + 0.25 * stop_penalty + 0.25 * special_penalty
    return round(score, 4)


# -------------------------------------------------------
# 2. Relevance scoring
# -------------------------------------------------------
def relevance_score(answer: str, question: str) -> float:
    """
    Uses get_relevance_score from text_mining.py
    Returns [0,1]
    """
    return get_relevance_score(answer, question)


# -------------------------------------------------------
# 3. Frequent words
# -------------------------------------------------------
def frequent_words(text: str, top_k=5, exclude_stopwords=True, stem=False) -> Dict[str, int]:
    tokens = tokenize(text, stem=stem)
    if exclude_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return dict(Counter(tokens).most_common(top_k))


# -------------------------------------------------------
# 4. Semantic similarity (Jaccard placeholder)
# -------------------------------------------------------
def semantic_similarity(a: str, b: str) -> float:
    """
    Placeholder for semantic similarity: Jaccard over token sets
    Returns [0,1]
    """
    t1 = set(tokenize(a))
    t2 = set(tokenize(b))
    if not t1 or not t2:
        return 0.0
    score = len(t1 & t2) / len(t1 | t2)
    return round(score, 4)
