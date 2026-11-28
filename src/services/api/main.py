"""FastAPI application: register the route modules.

uvicorn src.services.api.main:app --reload
"""

from fastapi import FastAPI

from src.core.logging_config import configure_logging
from src.services.api.routes import model, predictions

configure_logging()
app = FastAPI(title="Telecom Churn API", version="1.0.0")
app.include_router(model.router)
app.include_router(predictions.router)
