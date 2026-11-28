"""Display pieces shared by more than one tab."""

import streamlit as st


def show_risk(result: dict) -> None:
    st.metric(f"{result['risk_level']} risk", f"{result['churn_probability']:.1%}")
    st.json(result)
