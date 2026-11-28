"""Streamlit dashboard entry point: page header and tab layout only.

    streamlit run src/services/ui/streamlit_app.py

Talks only to the FastAPI backend (API_URL), never to the database or model.
Each tab lives in src/services/ui/tabs/.
"""

import streamlit as st

from src.core.config import API_URL
from src.core.logging_config import configure_logging
from src.services.ui.api_client import api
from src.services.ui.tabs import customer_lookup, new_prediction, risk_insights

configure_logging()

st.set_page_config(page_title="Telecom Churn", layout="wide")
st.title("Telecom Customer Churn")
health = api("GET", "/health")
st.caption(f"API {API_URL} · model {health and health.get('model_version')}")

risk_tab, lookup_tab, predict_tab = st.tabs(
    ["Risk insights", "Customer lookup", "New prediction"]
)
with risk_tab:
    risk_insights.render()
with lookup_tab:
    customer_lookup.render()
with predict_tab:
    new_prediction.render()
