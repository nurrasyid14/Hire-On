# evaluation/scorer.py

from typing import Dict, Any
from QnA.text_mining import (
    get_sentiment_score,
    get_relevance_score,
)

# -------------------------------------------------------
# Score formula helper
# -------------------------------------------------------
def compute_combined_score(sentiment: float, relevance: float) -> float:
    """
    Computes final score using your formula:

    Layak = ( relevance + (sentiment + 1)/2 ) / 2

    where:
    - sentiment is in [-1,1]
    - relevance is in [0,1]

    Returns final score in [0,1].
    """
    sentiment_norm = (sentiment + 1) / 2  # map [-1,1] -> [0,1]
    score = (relevance + sentiment_norm) / 2
    return max(0.0, min(1.0, score))


# -------------------------------------------------------
# Main scoring function
# -------------------------------------------------------
def score_answer(answer: str, question_text: str) -> Dict[str, float]:
    """
    Compute sentiment, relevance, and final score for a single answer.

    Returns:
        {
            "sentiment": float [-1,1],
            "relevance": float [0,1],
            "final_score": float [0,1]
        }
    """

    sentiment = get_sentiment_score(answer)
    relevance = get_relevance_score(answer, question_text)
    final_score = compute_combined_score(sentiment, relevance)

    return {
        "sentiment": float(sentiment),
        "relevance": float(relevance),
        "final_score": float(final_score),
    }


# -------------------------------------------------------
# Wage expectation evaluator
# -------------------------------------------------------
def evaluate_wage(
    expected_salary: float,
    standard_salary: float,
    golden_ratio: float = 1.618
) -> Dict[str, Any]:
    """
    Evaluate wage expectation based on your rules:

    - If expected > standard * golden_ratio → reject
    - Else if expected in [0.8, 1.0] * standard:
          accepted, but if expected > standard → sentiment -= 0.05
    - Else if expected < 0.8 * standard:
          accepted, company pays standard wage

    Output:
        {
            "status": True/False,
            "adjust_sentiment": float,
            "ratio": expected/standard
        }
    """

    if not standard_salary or standard_salary <= 0:
        return {
            "status": False,
            "adjust_sentiment": 0.0,
            "ratio": 0.0
        }

    ratio = expected_salary / standard_salary
    adjust_sentiment = 0.0

    # Rule 1: Reject if demand too high
    if expected_salary > standard_salary * golden_ratio:
        return {
            "status": False,
            "adjust_sentiment": 0.0,
            "ratio": ratio
        }

    # Rule 2: Borderline region 0.8 - 1.0
    if 0.8 <= ratio <= golden_ratio:
        if ratio > 1.0:
            adjust_sentiment = -0.05  # reduce sentiment
        return {
            "status": True,
            "adjust_sentiment": adjust_sentiment,
            "ratio": ratio
        }

    # Rule 3: If below 0.8 → accepted, paid standard
    if ratio < 0.8:
        return {
            "status": True,
            "adjust_sentiment": 0.0,
            "ratio": ratio
        }

    # Default safe fallback
    return {
        "status": True,
        "adjust_sentiment": 0.0,
        "ratio": ratio
    }


# -------------------------------------------------------
# Aggregate all scores into final result
# -------------------------------------------------------
def summarize_scores(score_list):
    """
    Given list of per-question scores, return average final_score.
    score_list example:
    [
        {"final_score": 0.93, "sentiment": 0.2, "relevance": 0.96},
        {...}
    ]
    """
    if not score_list:
        return 0.0

    avg_score = sum(s["final_score"] for s in score_list) / len(score_list)
    return float(avg_score)

__all__ = [
    "score_answer",
    "evaluate_wage",
    "summarize_scores",
    "compute_combined_score",
    ]