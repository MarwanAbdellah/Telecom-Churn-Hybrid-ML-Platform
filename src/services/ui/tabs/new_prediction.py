"""New prediction tab: a form that sends only the features the saved model uses."""

import streamlit as st

from src.core.config import CONTRACT_TYPES, PLAN_TYPES, REGIONS
from src.services.ui.api_client import api
from src.services.ui.widgets import show_risk


def render() -> None:
    info = api("GET", "/model/info") or {"features": []}
    st.caption(f"The saved model uses: {', '.join(info['features'])}")
    with st.form("predict"):
        c1, c2, c3 = st.columns(3)
        payload = {
            "region": c1.selectbox("Region", REGIONS),
            "plan_type": c2.selectbox("Plan", PLAN_TYPES),
            "contract_type": c3.selectbox("Contract", CONTRACT_TYPES),
            "age": c1.number_input("Age", 18, 100, 35),
            "tenure_months": c2.number_input("Tenure (months)", 0, 600, 12),
            "monthly_fee": c3.number_input("Monthly fee", 0.0, 2000.0, 200.0),
            "autopay": int(c1.checkbox("Autopay", True)),
            "avg_daily_minutes": c2.number_input(
                "Avg daily minutes", 0.0, 2000.0, 50.0
            ),
            "avg_daily_data_gb": c3.number_input("Avg daily data GB", 0.0, 100.0, 1.2),
            "support_calls_30d": c1.number_input("Support calls (30d)", 0, 100, 1),
            "late_payments_30d": c2.number_input("Late payments (30d)", 0, 100, 0),
            "days_since_last_activity": c3.number_input(
                "Days since activity", 0, 365, 2
            ),
        }
        submitted = st.form_submit_button("Predict")
    if submitted:
        # send only what the saved model needs
        body = {k: v for k, v in payload.items() if k in info["features"]} or payload
        result = api("POST", "/predict", json=body)
        if result:
            show_risk(result)
