"""Customer lookup tab: the stored score for one customer."""

import streamlit as st

from src.services.ui.api_client import api
from src.services.ui.widgets import show_risk


def render() -> None:
    customer_id = st.number_input("Customer ID", min_value=1, value=1024, step=1)
    if st.button("Get stored risk"):
        result = api("GET", f"/customers/{int(customer_id)}/risk")
        if result:
            show_risk(result)
