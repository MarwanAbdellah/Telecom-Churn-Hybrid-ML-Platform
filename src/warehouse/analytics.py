"""SQL for the `analytics` schema: the dbt Gold table customer_churn_features."""

import pandas as pd
from sqlalchemy import text

GOLD_TABLE = "analytics.customer_churn_features"

# Every Gold customer plus aggregates of their live events (NULL when none)
GOLD_WITH_LIVE_SQL = f"""
WITH live AS (
    SELECT customer_id,
           count(*) FILTER (WHERE event_type = 'usage')  AS live_usage_events,
           sum(usage_minutes)                            AS live_minutes,
           sum(data_gb)                                  AS live_data_gb,
           sum(support_call)                             AS live_support_calls,
           sum(late_payment)                             AS live_late_payments,
           count(DISTINCT created_at::date) FILTER (WHERE event_type = 'usage')
                                                         AS live_active_days
    FROM raw.live_events
    GROUP BY customer_id
)
SELECT g.*, l.live_usage_events, l.live_minutes, l.live_data_gb,
       l.live_support_calls, l.live_late_payments, l.live_active_days
FROM {GOLD_TABLE} g
LEFT JOIN live l USING (customer_id)
"""


def gold_features(engine) -> pd.DataFrame:
    return pd.read_sql(text(f"SELECT * FROM {GOLD_TABLE}"), engine)


def gold_with_live_aggregates(engine) -> pd.DataFrame:
    return pd.read_sql(text(GOLD_WITH_LIVE_SQL), engine)
