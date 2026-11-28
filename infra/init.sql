-- Runs once on an empty Postgres volume (docker-entrypoint-initdb.d), connected
-- to the warehouse database (POSTGRES_DB=telco).

-- Airflow metadata lives in its own database on the same server
CREATE DATABASE airflow;

CREATE SCHEMA IF NOT EXISTS raw;        -- warehouse inputs (batch + live)
CREATE SCHEMA IF NOT EXISTS analytics;  -- dbt staging views + Gold features
CREATE SCHEMA IF NOT EXISTS serving;    -- latest churn score per customer

CREATE TABLE IF NOT EXISTS raw.customers (
    customer_id   INTEGER PRIMARY KEY,
    age           INTEGER NOT NULL,
    region        TEXT NOT NULL,
    plan_type     TEXT NOT NULL,
    contract_type TEXT NOT NULL,
    tenure_months INTEGER NOT NULL,
    monthly_fee   DOUBLE PRECISION NOT NULL,
    autopay       INTEGER NOT NULL,
    churned       INTEGER NOT NULL
);

-- Silver: one row per customer per day (events grouped by spark/batch_etl.py)
CREATE TABLE IF NOT EXISTS raw.daily_activity (
    customer_id   INTEGER NOT NULL,
    activity_date DATE NOT NULL,
    events        INTEGER NOT NULL,
    usage_minutes DOUBLE PRECISION NOT NULL,
    data_gb       DOUBLE PRECISION NOT NULL,
    support_calls INTEGER NOT NULL,
    late_payments INTEGER NOT NULL,
    PRIMARY KEY (customer_id, activity_date)
);

CREATE TABLE IF NOT EXISTS raw.live_events (
    event_id      TEXT PRIMARY KEY,
    customer_id   INTEGER NOT NULL,
    event_type    TEXT NOT NULL CHECK (event_type IN ('usage', 'support', 'late_payment')),
    usage_minutes DOUBLE PRECISION NOT NULL,
    data_gb       DOUBLE PRECISION NOT NULL,
    support_call  INTEGER NOT NULL,
    late_payment  INTEGER NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL,
    ingested_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS live_events_customer_idx ON raw.live_events (customer_id);

CREATE TABLE IF NOT EXISTS serving.predictions (
    customer_id       INTEGER PRIMARY KEY,
    churn_probability DOUBLE PRECISION NOT NULL,
    risk_level        TEXT NOT NULL CHECK (risk_level IN ('Low', 'Medium', 'High')),
    model_version     TEXT NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
