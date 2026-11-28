"""Hybrid features: Gold row per customer + aggregates of their live events."""

import pandas as pd

from src.warehouse.analytics import gold_with_live_aggregates


def combine_live(df: pd.DataFrame) -> pd.DataFrame:
    """Blend recent live activity into the Gold features (pure, testable)."""
    out = df.copy()
    live = out.filter(like="live_").fillna(0)
    days = out["active_days"] + live["live_active_days"]
    minutes = out["total_minutes"] + live["live_minutes"]
    data_gb = out["total_data_gb"] + live["live_data_gb"]
    out["avg_daily_minutes"] = (minutes / days.where(days > 0)).fillna(0).round(2)
    out["avg_daily_data_gb"] = (data_gb / days.where(days > 0)).fillna(0).round(3)
    out["support_calls_30d"] += live["live_support_calls"].astype(int)
    out["late_payments_30d"] += live["live_late_payments"].astype(int)
    # any live event means the customer is active right now
    has_live = df["live_usage_events"].notna()
    out.loc[has_live, "days_since_last_activity"] = 0
    return out


def load_features(engine, customer_ids: list[int] | None = None) -> pd.DataFrame:
    """Blended features for every customer, or only the given ones."""
    df = combine_live(gold_with_live_aggregates(engine))
    return df if customer_ids is None else df[df["customer_id"].isin(customer_ids)]
