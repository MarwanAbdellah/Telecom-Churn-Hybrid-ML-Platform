"""Schema / key / count checks for the source CSVs.

    uv run python -m scripts.validate_dataset [--source data/source]

Exits non-zero on the first broken file. Checks schemas and IDs, not a fixed
row count, so any generated dataset size passes.
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

from src.core.config import CONTRACT_TYPES, PLAN_TYPES, REGIONS, SOURCE_DIR
from src.core.logging_config import configure_logging, get_logger

logger = get_logger(__name__)

PROFILE_COLUMNS = [
    "customer_id",
    "age",
    "region",
    "plan_type",
    "contract_type",
    "tenure_months",
    "monthly_fee",
    "autopay",
    "churned",
]
ACTIVITY_COLUMNS = [
    "event_id",
    "customer_id",
    "activity_date",
    "usage_minutes",
    "data_gb",
    "support_call",
    "late_payment",
]
ACTIVITY_FILE = re.compile(r"activity_(\d{4}-\d{2}-\d{2})\.csv")


def check(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def validate_profiles(df: pd.DataFrame) -> list[str]:
    errors: list[str] = []
    check(list(df.columns) == PROFILE_COLUMNS, f"columns {list(df.columns)}", errors)
    if errors:
        return errors
    check(len(df) > 0, "no rows", errors)
    check(not df.isna().any().any(), "null values", errors)
    check(df["customer_id"].is_unique, "duplicate customer_id", errors)
    check(df["region"].isin(REGIONS).all(), "unknown region", errors)
    check(df["plan_type"].isin(PLAN_TYPES).all(), "unknown plan_type", errors)
    check(df["contract_type"].isin(CONTRACT_TYPES).all(), "bad contract_type", errors)
    for flag in ("autopay", "churned"):
        check(df[flag].isin([0, 1]).all(), f"{flag} not 0/1", errors)
    check((df["age"] >= 18).all(), "age below 18", errors)
    check((df[["tenure_months", "monthly_fee"]] >= 0).all().all(), "negative", errors)
    return errors


def validate_activity(df: pd.DataFrame, day: str, customer_ids: set) -> list[str]:
    errors: list[str] = []
    check(list(df.columns) == ACTIVITY_COLUMNS, f"columns {list(df.columns)}", errors)
    if errors:
        return errors
    check(not df.isna().any().any(), "null values", errors)
    check(df["event_id"].is_unique, "duplicate event_id", errors)
    check((df["activity_date"] == day).all(), "activity_date != file date", errors)
    check(df["customer_id"].isin(customer_ids).all(), "unknown customer_id", errors)
    for flag in ("support_call", "late_payment"):
        check(df[flag].isin([0, 1]).all(), f"{flag} not 0/1", errors)
    check((df[["usage_minutes", "data_gb"]] >= 0).all().all(), "negative", errors)
    return errors


def validate_source(source: Path = SOURCE_DIR) -> dict:
    """Validate every source CSV; raise ValueError listing all problems."""
    profiles_path = source / "customer_profiles.csv"
    if not profiles_path.exists():
        raise FileNotFoundError(f"{profiles_path} missing")
    profiles = pd.read_csv(profiles_path)
    problems = [f"customer_profiles.csv: {e}" for e in validate_profiles(profiles)]
    customer_ids = set(profiles["customer_id"])

    files = sorted(p for p in source.glob("activity_*.csv"))
    if not files:
        problems.append("no activity_YYYY-MM-DD.csv files")
    events = 0
    seen_ids: set[str] = set()
    for path in files:
        match = ACTIVITY_FILE.fullmatch(path.name)
        if not match:
            problems.append(f"{path.name}: name is not activity_YYYY-MM-DD.csv")
            continue
        df = pd.read_csv(path)
        problems += [
            f"{path.name}: {e}" for e in validate_activity(df, match[1], customer_ids)
        ]
        if "event_id" in df:
            ids = set(df["event_id"])
            if ids & seen_ids:
                problems.append(f"{path.name}: event_id repeated from another day")
            seen_ids |= ids
        events += len(df)

    if problems:
        logger.error("Source validation failed with %d problems", len(problems))
        raise ValueError("source validation failed:\n  " + "\n  ".join(problems))
    summary = {
        "customers": len(profiles),
        "activity_files": len(files),
        "events": events,
    }
    logger.info("Source validation passed: %s", summary)
    return summary


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=SOURCE_DIR)
    args = parser.parse_args()
    try:
        validate_source(args.source)
    except (ValueError, FileNotFoundError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
