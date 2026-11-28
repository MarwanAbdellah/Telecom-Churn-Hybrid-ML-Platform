# 📡 Telecom Churn Hybrid Data & ML Platform

[![CI](https://github.com/MarwanAbdellah/Telecom-Churn-Hybrid-ML-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/MarwanAbdellah/Telecom-Churn-Hybrid-ML-Platform/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.3.2-017CEE.svg)](https://airflow.apache.org/)
[![PySpark](https://img.shields.io/badge/PySpark-4.0.1-E25A1C.svg)](https://spark.apache.org/docs/latest/api/python/)
[![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-3.9%20KRaft-231F20.svg)](https://kafka.apache.org/)
[![dbt](https://img.shields.io/badge/dbt-postgres-FF694B.svg)](https://www.getdbt.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)](https://www.postgresql.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9-orange.svg)](https://scikit-learn.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B.svg)](https://streamlit.io/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://docs.docker.com/compose/)
[![uv](https://img.shields.io/badge/uv-managed-green.svg)](https://docs.astral.sh/uv/)
[![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC.svg)](https://docs.pytest.org/)
[![Ruff](https://img.shields.io/badge/lint-ruff-E6001A.svg)](https://docs.astral.sh/ruff/)
[![Black](https://img.shields.io/badge/format-black-000000.svg)](https://github.com/psf/black)

**Telecom Churn Hybrid Data & ML Platform** predicts which telecom customers will churn (`churned`: 0 = stays, 1 = leaves). It has two data paths. The daily batch path (Airflow → PySpark → PostgreSQL → dbt) turns 120,000 customer profiles and 1,020,000 activity events into one Gold feature row per customer. The streaming path (Kafka → Spark Structured Streaming) runs all the time and stores live events. A scoring worker joins the two, so when a customer calls support, their risk score changes about 20 seconds later instead of at the next daily batch. Everything runs in Docker Compose.

Assignment 05 (Route Academy):

- **Batch:** CSV → Airflow → Bronze → PySpark Silver Parquet → PostgreSQL `raw` → dbt Gold
- **Streaming:** producer → Kafka `telco.activity.raw` → Spark Structured Streaming → `raw.live_events`
- **ML:** Gold → Filter / Wrapper / Embedded feature selection (CV on the training split) → train → `artifacts/`
- **Serving:** scoring worker (Gold + live events + saved model) → `serving.predictions` → FastAPI → Streamlit

<p align="center">
  <img src="docs/architecture.png" alt="Architecture: daily CSVs flow through Airflow, Bronze and PySpark Silver into PostgreSQL raw and dbt Gold; a producer sends events through Kafka and Spark Streaming into raw.live_events; the ML DAG trains a model from Gold; the scoring worker joins Gold, live aggregates and the model into serving.predictions, served by FastAPI and shown in Streamlit" width="560">
</p>

---

## Tools and where each one fits

| Tool | Job here | Why this tool |
|---|---|---|
| Airflow 3 | Runs the daily batch DAG; the ML DAG is triggered by hand | Scheduling, retries and run history for finite jobs. It never runs the endless stream. |
| PySpark | Batch ETL (Bronze → Silver → warehouse) and Structured Streaming | One engine for 1M+ batch rows and the live stream |
| PostgreSQL | `raw`, `analytics` and `serving` schemas, plus the Airflow metadata DB | A queryable warehouse that dbt, the worker and the API all share |
| dbt | Staging views + the Gold `customer_churn_features` table + data tests | SQL transforms with tests, rebuilt per batch and never per Kafka event |
| Kafka (KRaft) | Topic `telco.activity.raw`, keyed by `customer_id` | Durable, replayable event log between the producer and Spark |
| scikit-learn | Preprocessing + LogisticRegression in one saved `Pipeline` | Fitted once in training. The worker and the API load the same file. |
| FastAPI / Streamlit | On-demand predictions and stored scores / dashboard | The API is the only thing the UI talks to |
| uv, Ruff, Black, pre-commit, pytest, GitHub Actions | Reproducible environment and quality checks | |

## Repository map

All Python application code lives in `src/`, grouped by how long it runs:

- `core/`: shared building blocks
- `pipelines/`: jobs that run and finish (Airflow triggers them)
- `services/`: processes that stay up
- `warehouse/`: every SQL statement, one module per Postgres schema (`raw`, `analytics`, `serving`). Services and pipelines call functions like `serving.recent_predictions(engine, 20)` and never write SQL inline.

Each file has one job. Orchestration, SQL, data, infrastructure and helper scripts stay at the top level.

```text
3rd_assignment/
├── src/
│   ├── core/
│   │   ├── config.py               settings: features, paths, DB, Kafka, Spark (env overridable)
│   │   ├── logging_config.py       one log format for every entry point
│   │   ├── db.py                   SQLAlchemy engine
│   │   ├── spark_session.py        SparkSession factory (batch + streaming)
│   │   └── model_service.py        load the saved model, predict, risk level (never trains)
│   ├── warehouse/                  all SQL, one module per Postgres schema
│   │   ├── raw.py                  live-event inserts, customer IDs
│   │   ├── analytics.py            Gold reads (alone, or with live aggregates)
│   │   └── serving.py              predictions: re-score state, upsert, API reads
│   ├── pipelines/
│   │   ├── etl/
│   │   │   ├── extract.py          source CSVs -> Bronze
│   │   │   ├── transform.py        Bronze -> clean, grouped Silver Parquet
│   │   │   ├── load.py             Silver -> raw.customers / raw.daily_activity
│   │   │   └── batch_etl.py        runner: one stage or all
│   │   └── training/
│   │       ├── data.py             load Gold + the one fixed train/test split
│   │       ├── check_gold.py       training-input checks
│   │       ├── feature_selection.py  Filter / Wrapper / Embedded, CV on train only
│   │       ├── evaluate.py         test-split metrics
│   │       ├── save.py             model + metrics artifacts (atomic)
│   │       └── train.py            runner: fit baseline + final, evaluate, save
│   └── services/
│       ├── streaming/
│       │   ├── setup_topics.py     create telco.activity.raw
│       │   ├── event_generator.py  build valid event JSON for existing customers
│       │   ├── producer.py         publish keyed events to Kafka
│       │   ├── parse.py            Kafka JSON -> validated events + flags
│       │   ├── sink.py             micro-batch -> raw.live_events (idempotent)
│       │   └── streaming_processor.py  runner: wires Kafka -> parse -> sink
│       ├── scoring/
│       │   ├── features.py         blend live aggregates into Gold features
│       │   ├── scoring_service.py  one scoring pass: pick customers, predict, upsert
│       │   └── scoring_worker.py   the loop: interval, --once, survive failures
│       ├── api/
│       │   ├── schemas.py          Pydantic request/response models
│       │   ├── routes/model.py     /health, /model/info, /predict (saved model)
│       │   ├── routes/predictions.py  /predictions/recent, /customers/{id}/risk, /analytics/summary
│       │   └── main.py             FastAPI app: registers the routers
│       └── ui/
│           ├── streamlit_app.py    entry: page header + tab layout
│           ├── api_client.py       the only HTTP call to the API
│           ├── widgets.py          risk metric + JSON shown by two tabs
│           └── tabs/               risk_insights.py, customer_lookup.py, new_prediction.py
├── dags/                           01_batch_pipeline.py (daily), 02_ml_training_pipeline.py (manual)
├── dbt/telco/                      dbt project, profile, sources, staging, marts, tests
├── data/source/                    source CSVs (not committed; scripts/generate_data.py)
├── data/{bronze,silver,checkpoints}/  generated layers (gitignored)
├── infra/                          init.sql (schemas/tables), airflow.Dockerfile, airflow-requirements.txt
├── scripts/                        validate_dataset.py, generate_data.py (instructor's generator)
├── artifacts/                      churn_model.joblib, metrics.json, feature_selection.json
├── tests/                          pytest suite
├── docs/                           architecture image
├── Dockerfile, docker-compose.yml, pyproject.toml, uv.lock
└── .github/workflows/ci.yml, .pre-commit-config.yaml, .env.example
```

Where each file named in the assignment brief lives:

| Brief path | This repository |
|---|---|
| `spark/batch_etl.py` | `src/pipelines/etl/batch_etl.py` (runner) + `extract.py`, `transform.py`, `load.py` |
| `spark/streaming_processor.py` | `src/services/streaming/streaming_processor.py` (runner) + `parse.py`, `sink.py` |
| `kafka_demo/setup_topics.py`, `producer.py` | `src/services/streaming/setup_topics.py`, `producer.py` (+ `event_generator.py`) |
| `ml/data.py`, `check_gold.py`, `feature_selection.py` | `src/pipelines/training/` (same names) |
| `ml/train.py` | `src/pipelines/training/train.py` (runner) + `evaluate.py`, `save.py` |
| `ml/model_service.py` | `src/core/model_service.py` |
| `workers/scoring_worker.py` | `src/services/scoring/scoring_worker.py` (loop) + `scoring_service.py`, `features.py`; SQL in `src/warehouse/` |
| `app/config.py` | `src/core/config.py` (+ `db.py`, `logging_config.py`) |
| `app/schemas.py`, `app/main.py` | `src/services/api/schemas.py`, `main.py` (+ `routes/model.py`, `routes/predictions.py`) |
| `ui/streamlit_app.py` | `src/services/ui/streamlit_app.py` (entry) + `api_client.py`, `widgets.py`, `tabs/` |
| `dags/`, `dbt/telco/`, `infra/init.sql`, `scripts/validate_dataset.py` | unchanged |

## Dataset

Synthetic, from the supplied generator (seed 42). There is no real customer data.

The CSVs are not committed. Rebuild them (identical, since the generator is seeded) before the first run:

```powershell
uv run python -m scripts.generate_data
```

- `customer_profiles.csv`: 120,000 customers. `churned` exists **only** here and is used only for training.
- `activity_YYYY-MM-DD.csv`: 12 days (2026-11-09 to 2026-11-20), 85,000 events per day = 1,020,000 events.
- Join key: `customer_id`. `scripts/validate_dataset.py` checks column order, nulls, unique keys, category values, 0/1 flags, non-negative numbers, that `activity_date` matches the file name, that every `customer_id` exists, and that no `event_id` repeats across days. It does not assume a fixed row count.

**Data layers:** Bronze holds the original files byte for byte. Silver is cleaned Parquet, with events grouped to one row per customer per day (`data/silver/daily_activity/activity_date=…`). PostgreSQL `raw` holds the warehouse inputs. Gold (`analytics.customer_churn_features`) is one dbt row per customer at one snapshot date, the last activity date.

**Gold features (12):** `region, plan_type, contract_type` and `age, tenure_months, monthly_fee, autopay, avg_daily_minutes, avg_daily_data_gb, support_calls_30d, late_payments_30d, days_since_last_activity`. Gold also keeps `customer_id`, `snapshot_date`, `churned` and the helper aggregates `active_days, total_minutes, total_data_gb`, which the worker uses to blend in live events. IDs, the snapshot date and the target never go into the model.

## Requirements

- Docker Desktop with Compose v2 and about 8 GB of RAM for Docker
- [uv](https://docs.astral.sh/uv/), for local tests and tools
- Internet access on the first run: images, plus Spark pulls the PostgreSQL JDBC and Kafka connector jars once into a cached volume

## Run it end to end

> Run every command from the repository root. Run `uv sync` first if you want the local tools.

### 1. Start the platform

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
```

Services: Postgres `localhost:5433` (demo/demo, DB `telco`), Kafka `localhost:9094`, Airflow http://localhost:8080 (airflow/airflow), API http://localhost:8000/docs, Streamlit http://localhost:8501.

Check the schemas:

```powershell
docker compose exec postgres psql -U demo -d telco -c "\dn"
```

### 2. Batch flow: CSV → Gold

In Airflow, unpause **01_batch_pipeline** and trigger it, or use the CLI:

```powershell
docker compose exec airflow-scheduler airflow dags unpause 01_batch_pipeline
docker compose exec airflow-scheduler airflow dags trigger 01_batch_pipeline
```

Verify Bronze, Silver, warehouse counts and Gold:

```powershell
Get-ChildItem data\bronze, data\silver\daily_activity | Select-Object -First 5
docker compose exec postgres psql -U demo -d telco -c "SELECT (SELECT count(*) FROM raw.customers) AS customers, (SELECT count(*) FROM raw.daily_activity) AS daily_rows, (SELECT count(*) FROM analytics.customer_churn_features) AS gold_rows, (SELECT count(DISTINCT customer_id) FROM analytics.customer_churn_features) AS gold_customers"
```

`dbt_test` passing means the Gold table has unique, non-null `customer_id`s, accepted category and label values, and non-null features.

### 3. ML flow: Gold → model

Trigger **02_ml_training_pipeline** by hand. It has no schedule:

```powershell
docker compose exec airflow-scheduler airflow dags unpause 02_ml_training_pipeline
docker compose exec airflow-scheduler airflow dags trigger 02_ml_training_pipeline
```

It writes `artifacts/feature_selection.json`, `artifacts/churn_model.joblib` and `artifacts/metrics.json`.

How the test set stays independent:

1. `src/pipelines/training/data.py` makes one stratified 80/20 split with a fixed seed.
2. `src/pipelines/training/feature_selection.py` compares **Filter** (`SelectKBest` with the ANOVA F-test), **Wrapper** (`RFE` with LogisticRegression) and **Embedded** (`SelectFromModel` with L1 LogisticRegression) on the 9 numeric features. It uses **5-fold stratified cross-validation on the training split only**, and the selector is refitted inside every fold. The best CV ROC-AUC wins; fewer features breaks a tie.
3. `src/pipelines/training/train.py` fits the final model (3 categorical + selected numeric features) and a 12-feature baseline on the training split. It then evaluates both **once** on the held-out test split.

### 4. Live flow: event → stored score → dashboard

The `spark-streaming` and `scoring-worker` services are already running. Publish events for existing customers:

```powershell
docker compose run --rm producer --count 20
docker compose run --rm producer --customer-id 1024 --event-type support --count 3
```

Check the stored event and the updated score:

```powershell
docker compose exec postgres psql -U demo -d telco -c "SELECT event_id, customer_id, event_type, support_call, late_payment, created_at FROM raw.live_events ORDER BY ingested_at DESC LIMIT 5"
docker compose exec postgres psql -U demo -d telco -c "SELECT * FROM serving.predictions WHERE customer_id = 1024"
```

The worker scores every Gold customer on its first pass, and again whenever the model version changes. After that, it re-scores only customers with live events newer than their stored score. Live aggregates are blended into Gold:

- usage averages include the live usage days
- live support and late-payment events add to the 30-day counts
- any live event sets `days_since_last_activity` to 0

### 5. API and dashboard

```powershell
curl.exe http://localhost:8000/health
curl.exe -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d '{\"region\":\"Cairo\",\"plan_type\":\"Basic\",\"contract_type\":\"Monthly\",\"age\":35,\"tenure_months\":12,\"monthly_fee\":200,\"autopay\":1,\"avg_daily_minutes\":50,\"avg_daily_data_gb\":1.2,\"support_calls_30d\":1,\"late_payments_30d\":0,\"days_since_last_activity\":2}'
curl.exe "http://localhost:8000/predictions/recent?limit=5"
```

| Route | Purpose |
|---|---|
| `GET /health` | API up, model loaded, model version |
| `POST /predict` | On-demand score from the saved model (no retraining) |
| `GET /predictions/recent` | Latest stored worker scores |
| `GET /customers/{id}/risk` | Stored score for one customer |
| `GET /analytics/summary` | Counts and average probability per risk level |
| `GET /model/info` | Model version and the exact features it uses |

`/predict` takes model features only; `churned` or `customer_id` gives a 422. **Only the features the saved model was trained on are required**, so you can send the full 12-field PDF example or just the selected features from `GET /model/info`. A request missing a feature the model needs gets a 422 that names the missing feature. Risk levels: Low < 0.30 ≤ Medium < 0.70 ≤ High.

Streamlit (http://localhost:8501) shows the risk summary, the latest scores, a customer lookup and a prediction form, all through the API.

## Local development and checks

```powershell
uv sync
uv run python -m scripts.validate_dataset
uv run ruff check .
uv run black --check .
uv run pytest -v
```

With the Docker services up, the modules also run from the host (they read `.env`: Postgres `localhost:5433`, Kafka `localhost:9094`):

```powershell
uv run python -m src.pipelines.training.check_gold
uv run python -m src.pipelines.training.feature_selection
uv run python -m src.pipelines.training.train
uv run python -m src.services.scoring.scoring_worker --once
uv run python -m src.services.streaming.producer --count 5
uv run uvicorn src.services.api.main:app --reload
uv run python -m streamlit run src/services/ui/streamlit_app.py
```

`tests/test_spark.py` needs Java and is skipped without it. CI installs Java and runs it. `tests/test_dags.py` loads the DAGs only where Airflow is installed. In the container, use `docker compose exec airflow-scheduler airflow dags list-import-errors`.

## Design notes

- **One model artifact.** Preprocessing and the classifier live in one `Pipeline`, fitted only in `src/pipelines/training/train.py`. `src/core/model_service.py` loads it for both the worker and the API and never refits.
- **Extract / Transform / Load.** `src/pipelines/etl/` has one file per stage (`extract.py`, `transform.py`, `load.py`); `batch_etl.py` runs one stage or all (`python -m src.pipelines.etl.batch_etl extract|transform|load`). Stages hand over through Bronze and Silver files, so the DAG retries a failed stage without redoing earlier ones.
- **Logging.** Every entry point calls `configure_logging()` (`src/core/logging_config.py`): one format with timestamp, level and module, and the level set by `LOG_LEVEL`. Spark's own output is lowered to WARN so pipeline lines stay readable. The worker logs a failed pass with its traceback and keeps running.
- **Idempotent reruns.** The batch ETL is a full refresh: Bronze is copied over, Silver is overwritten, and the warehouse tables are truncated and reloaded. Streaming inserts use `ON CONFLICT (event_id) DO NOTHING`, so replayed micro-batches don't duplicate rows. The worker upserts one row per customer.
- **Training runs in its own process.** The ML DAG runs `train_evaluate_save` as `python -m src.pipelines.training.train`, not inside Airflow's task process. That process imports `dill`, which hooks Python's pickler; a model saved there would need `dill` wherever it is loaded. `save.py` fails the save if the artifact references `dill`.
- **Boundaries from the brief.** Airflow never hosts the endless stream. dbt is rebuilt per batch and never per event. The worker does the hybrid join at scoring time.
