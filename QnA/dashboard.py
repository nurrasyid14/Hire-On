# QnA/dashboard.py
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from QnA import text_mining


def plot_performance_bar(questions_labels, scores, threshold=0.8):
    # ensure lengths match
    x = list(questions_labels)
    y = [float(s) for s in scores]

    # if mismatch, truncate longer list to shorter
    n = min(len(x), len(y))
    x = x[:n]
    y = y[:n]

    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=y, name="Candidate Score"))
    # threshold line
    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Pass Threshold ({threshold})",
        annotation_position="top right"
    )

    fig.update_layout(
        title="Score per Question",
        yaxis_title="Score (0.0 - 1.0)",
        yaxis_range=[0, 1.05],
        hovermode="x unified",
        margin=dict(l=20, r=20, t=50, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)


def render_metrics(final_score, status, position, wage):
    st.markdown("## Final Metrics")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Position", position)
    c2.metric("Average Score", f"{final_score:.2f}")

    # Decide friendly status text
    status_text = status
    if isinstance(status, str):
        if status.lower() in {"layak", "accepted", "accept"}:
            display_status = "Layak (Accepted)"
        elif status.lower() in {"dipertimbangkan", "considered", "consider"}:
            display_status = "Dipertimbangkan"
        else:
            display_status = "Tidak Layak"
    else:
        display_status = "N/A"

    # Show metric
    c3.metric("Final Verdict", display_status)
    try:
        wage_num = float(wage)
        c4.metric("Wage Offered", f"Rp {wage_num:,.0f}")
    except Exception:
        c4.metric("Wage Offered", str(wage))


def render_keyword_analysis(answers_list):
    st.markdown("## Keyword Analysis")
    top_words = text_mining.extract_top_keywords(answers_list, top_n=5)
    if top_words:
        df_keywords = pd.DataFrame(top_words, columns=["Stemmed Keyword", "Frequency"])
        df_keywords.index = np.arange(1, len(df_keywords) + 1)
        st.markdown("Most frequent stemmed keywords (top 5):")
        st.table(df_keywords)
    else:
        st.info("No substantial text data available for keyword analysis.")


def render_full_report(dashboard_data):
    if not dashboard_data:
        st.error("Could not load interview data. Please ensure the interview was completed and data files exist.")
        return

    score_list = dashboard_data.get("scores_list", [])
    q_labels = dashboard_data.get("questions_list", [])
    answers_list = dashboard_data.get("answers_list", [])

    # Cap to the first 18 (L1,L2,Q1..Q16)
    q_labels = q_labels[:18]
    score_list = score_list[:18]

    render_metrics(
        final_score=dashboard_data.get("final_score", 0.0),
        status=dashboard_data.get("final_status", "N/A"),
        position=dashboard_data.get("position", "N/A"),
        wage=dashboard_data.get("final_wage", 0)
    )

    st.divider()

    if score_list and q_labels:
        plot_performance_bar(q_labels, score_list)
    else:
        st.warning("Insufficient data to generate performance bar chart.")

    st.divider()

    render_keyword_analysis(answers_list)

__all__ = [
    "render_full_report",
    "render_metrics",
    "plot_performance_bar",
    "render_keyword_analysis",
]
        