"""New prediction tab: a form with only the features the saved model uses."""

import streamlit as st

from src.core.config import CONTRACT_TYPES, PLAN_TYPES, REGIONS
from src.services.ui.api_client import api
from src.services.ui.widgets import show_risk

# one input per possible feature; the form draws only those /model/info lists
INPUTS = {
    "region": lambda c: c.selectbox("Region", REGIONS),
    "plan_type": lambda c: c.selectbox("Plan", PLAN_TYPES),
    "contract_type": lambda c: c.selectbox("Contract", CONTRACT_TYPES),
    "age": lambda c: c.number_input("Age", 18, 100, 35),
    "tenure_months": lambda c: c.number_input("Tenure (months)", 0, 600, 12),
    "monthly_fee": lambda c: c.number_input("Monthly fee", 0.0, 2000.0, 200.0),
    "autopay": lambda c: int(c.checkbox("Autopay", True)),
    "avg_daily_minutes": lambda c: c.number_input(
        "Avg daily minutes", 0.0, 2000.0, 50.0
    ),
    "avg_daily_data_gb": lambda c: c.number_input("Avg daily data GB", 0.0, 100.0, 1.2),
    "support_calls_30d": lambda c: c.number_input("Support calls (30d)", 0, 100, 1),
    "late_payments_30d": lambda c: c.number_input("Late payments (30d)", 0, 100, 0),
    "days_since_last_activity": lambda c: c.number_input(
        "Days since activity", 0, 365, 2
    ),
}


def render() -> None:
    info = api("GET", "/model/info") or {"features": []}
    features = [f for f in INPUTS if f in info["features"]]
    st.caption(f"The saved model uses {len(features)} features: {', '.join(features)}")
    with st.form("predict"):
        payload = {}
        # a new row of 3 columns each time, so a short checkbox can't shift a column up
        for start in range(0, len(features), 3):
            row = features[start : start + 3]
            for col, f in zip(st.columns(3), row):
                payload[f] = INPUTS[f](col)
        submitted = st.form_submit_button("Predict")
    if submitted:
        result = api("POST", "/predict", json=payload)
        if result:
            show_risk(result)
