"""SQLAlchemy engine for the warehouse (raw / analytics / serving schemas)."""

from sqlalchemy import create_engine

from src.core.config import DATABASE_URL


def get_engine():
    return create_engine(DATABASE_URL, pool_pre_ping=True)
