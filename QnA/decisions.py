# QnA/decisions.py
from typing import List, Dict
import math

PHI = (1 + 5 ** 0.5) / 2  # golden ratio ~1.618
PASS_THRESHOLD = 0.8
CONSIDER_THRESHOLD = 0.6


class DecisionEngine:
    def __init__(self, company_budget: int):
        self.company_budget = float(company_budget)

    @staticmethod
    def determine_difficulty(months: int) -> str:
        if months < 12:
            return "beginner"
        elif 12 <= months < 24:
            return "intermediate"
        else:
            return "advanced"

    @staticmethod
    def compute_final_score(scores: List[float], sentiment: float) -> float:
        """
        scores: list of per-question relevance scores (0..1)
        sentiment: aggregated sentiment (-1..1)
        """
        if not scores:
            avg_scores = 0.0
        else:
            avg_scores = sum(scores) / len(scores)
        sent_component = (sentiment + 1.0) / 2.0  # map to [0,1]
        final = (avg_scores + sent_component) / 2.0
        return round(float(final), 4)

    def _wage_evaluation(self, expectation: float):
        """
        Returns (action, penalty, final_wage)
        action: 'reject', 'accept', 'accept_with_penalty'
        penalty: numeric penalty to subtract from final score (e.g., 0.05)
        final_wage: what company will pay (int)
        """
        ratio = expectation / self.company_budget if self.company_budget > 0 else float("inf")

        # Case 1: demand more than golden ratio => immediate reject
        if ratio > PHI:
            return "reject", 0.0, 0.0

        # Case 2: demand > company_budget but <= PHI => accept but small penalty (sentiment point reduced)
        if expectation > self.company_budget and ratio <= PHI:
            return "accept_with_penalty", 0.05, self.company_budget

        # Case 3: between 0.8 and PHI (and <= company budget) => accept
        if 0.8 <= ratio <= PHI:
            return "accept", 0.0, expectation

        # Case 4: less than 0.8 => accept, company pays standard budget
        return "accept", 0.0, self.company_budget

    def judge(
        self,
        question_scores: List[float],
        sentiment: float,
        months_experience: int,
        wage_expectation: float
    ) -> Dict[str, any]:
        difficulty = self.determine_difficulty(months_experience)
        base_score = self.compute_final_score(question_scores, sentiment)

        wage_action, penalty, final_wage = self._wage_evaluation(float(wage_expectation))

        # If wage_action is reject => override and force reject
        if wage_action == "reject":
            return {
                "difficulty": difficulty,
                "base_score": base_score,
                "penalty": penalty,
                "final_score": 0.0,
                "label": "Tidak Layak",
                "wage_decision": wage_action,
                "final_wage": 0.0,
                "threshold_used": PASS_THRESHOLD
            }

        # Apply penalty (subtract)
        final_score = max(0.0, base_score - penalty)

        # Decide label
        if final_score >= PASS_THRESHOLD:
            label = "Layak"
        elif final_score >= CONSIDER_THRESHOLD:
            label = "Dipertimbangkan"
        else:
            label = "Tidak Layak"

        return {
            "difficulty": difficulty,
            "base_score": base_score,
            "penalty": penalty,
            "final_score": round(final_score, 4),
            "label": label,
            "wage_decision": wage_action,
            "final_wage": float(final_wage),
            "threshold_used": PASS_THRESHOLD
        }


FinalDecisions = DecisionEngine
