"""SQL for the `serving` schema: predictions, one latest row per customer."""

from sqlalchemy import text

STALE_SQL = """
SELECT DISTINCT e.customer_id
FROM raw.live_events e
LEFT JOIN serving.predictions p USING (customer_id)
WHERE p.customer_id IS NULL OR e.ingested_at > p.updated_at
"""

UPSERT_SQL = """
INSERT INTO serving.predictions
    (customer_id, churn_probability, risk_level, model_version, updated_at)
VALUES (:customer_id, :churn_probability, :risk_level, :model_version, :scored_at)
ON CONFLICT (customer_id) DO UPDATE SET
    churn_probability = EXCLUDED.churn_probability,
    risk_level = EXCLUDED.risk_level,
    model_version = EXCLUDED.model_version,
    updated_at = EXCLUDED.updated_at
"""

SUMMARY_SQL = """
SELECT risk_level, count(*) AS customers,
       round(avg(churn_probability)::numeric, 4)::float AS avg_probability
FROM serving.predictions
GROUP BY risk_level
"""


def _rows(engine, sql: str, **params) -> list[dict]:
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(sql), params)]


# ------------------------------------------------------------- worker side
def scoring_state(engine, model_version: str) -> tuple:
    """(scored_at, rows stored for this model version, customers needing a re-score)."""
    with engine.connect() as conn:
        # taken before reading events, so events arriving mid-pass stay stale
        scored_at = conn.execute(text("SELECT now()")).scalar()
        stored = conn.execute(
            text("SELECT count(*) FROM serving.predictions WHERE model_version = :v"),
            {"v": model_version},
        ).scalar()
        stale = [r[0] for r in conn.execute(text(STALE_SQL))]
    return scored_at, stored, stale


def upsert_predictions(engine, rows: list[dict]) -> None:
    with engine.begin() as conn:
        conn.execute(text(UPSERT_SQL), rows)


# ---------------------------------------------------------------- API side
def recent_predictions(engine, limit: int) -> list[dict]:
    return _rows(
        engine,
        "SELECT * FROM serving.predictions ORDER BY updated_at DESC, customer_id "
        "LIMIT :limit",
        limit=limit,
    )


def customer_prediction(engine, customer_id: int) -> dict | None:
    rows = _rows(
        engine,
        "SELECT * FROM serving.predictions WHERE customer_id = :cid",
        cid=customer_id,
    )
    return rows[0] if rows else None


def risk_summary(engine) -> list[dict]:
    return _rows(engine, SUMMARY_SQL)
