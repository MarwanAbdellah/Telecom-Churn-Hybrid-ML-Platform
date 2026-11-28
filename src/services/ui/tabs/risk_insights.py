"""Risk insights tab: counts per risk level and the most recently updated scores."""

import pandas as pd
import streamlit as st

from src.services.ui.api_client import api


def render() -> None:
    summary = api("GET", "/analytics/summary") or {"by_risk_level": {}}
    levels = summary["by_risk_level"]
    cols = st.columns(4)
    cols[0].metric("Customers scored", f"{summary.get('total_scored', 0):,}")
    for col, level in zip(cols[1:], ["High", "Medium", "Low"]):
        col.metric(f"{level} risk", f"{levels.get(level, {}).get('customers', 0):,}")
    if levels:
        st.bar_chart(pd.DataFrame(levels.values()).set_index("risk_level")["customers"])
    st.subheader("Most recently updated scores")
    st.caption("The 20 customers the scoring worker scored most recently")
    recent = api("GET", "/predictions/recent", params={"limit": 20}) or []
    st.dataframe(pd.DataFrame(recent), use_container_width=True, hide_index=True)
