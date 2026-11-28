"""The dashboard's only way to the backend: one HTTP call to the FastAPI service."""

import requests
import streamlit as st

from src.core.config import API_URL
from src.core.logging_config import get_logger

logger = get_logger(__name__)


def api(method: str, path: str, **kwargs):
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=10, **kwargs)
    except requests.RequestException as error:
        logger.error("API not reachable at %s: %s", API_URL, error)
        st.error(f"API not reachable at {API_URL}: {error}")
        st.stop()
    if not response.ok:
        logger.warning(
            "%s %s -> %d: %s", method, path, response.status_code, response.text
        )
        st.error(f"{path} -> {response.status_code}: {response.text}")
        return None
    return response.json()
