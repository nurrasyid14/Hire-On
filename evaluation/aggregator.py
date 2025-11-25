# evaluation/aggregator.py

import pandas as pd
from pathlib import Path
import json

from QnA.text_mining import get_sentiment_score
from .scorer import score_answer, evaluate_wage, summarize_scores
from .analyser import clarity_score, relevance_score

# Directories
USERS_DIR = Path.cwd() / "users"
REPORTS_DIR = Path.cwd() / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def build_dashboard(user_id: str, company_budget: int):
    """
    Aggregates all data for a user and produces:
    reports/{user_id}.csv
    """
    meta_path = USERS_DIR / f"{user_id}.json"
    report_path = REPORTS_DIR / f"{user_id}.csv"
    out_path = REPORTS_DIR / f"{user_id}.csv"

    # --- Load user metadata ---
    with open(meta_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    # --- Load QnA CSV ---
    df = pd.read_csv(report_path)
    question_cols = [c for c in df.columns if c.startswith("Q")]

    clarity_list = []
    relevance_list = []
    grades = []

    # --- Process each question ---
    for q in question_cols:
        question_text = df[q].iloc[0]
        answer_text = df[q].iloc[1]

        # Scores from analyser
        clarity_list.append(clarity_score(answer_text))
        relevance_list.append(relevance_score(answer_text, question_text))

        # Score from scorer (sentiment + relevance)
        score_data = score_answer(answer_text, question_text)
        grades.append(score_data["final_score"])

    # --- Final decision ---
    wage_expectation = metadata.get("wage_expectation", 0)
    # Evaluate wage, adjust if needed
    wage_eval = evaluate_wage(wage_expectation, company_budget)
    final_score = summarize_scores([{"final_score": g} for g in grades])

    if not wage_eval["status"]:
        final_decision = "Rejected"
        final_wage = 0
    else:
        final_decision = "Accepted"
        final_wage = wage_expectation if wage_expectation > 0 else company_budget

    # --- Build dashboard row ---
    result = {
        "UserID": user_id,
        **metadata,
        "avg_sentiment_score": round(final_score, 4),
        "avg_clarity": round(sum(clarity_list) / len(clarity_list), 4) if clarity_list else 0.0,
        "avg_relevance": round(sum(relevance_list) / len(relevance_list), 4) if relevance_list else 0.0,
        "final_decision": final_decision,
        "final_score": round(final_score, 4),
        "final_wage": final_wage
    }

    # Save CSV
    pd.DataFrame([result]).to_csv(out_path, index=False)

    return result
