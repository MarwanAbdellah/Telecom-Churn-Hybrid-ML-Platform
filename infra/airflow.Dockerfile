# Airflow + Java (PySpark batch ETL) + ML libraries + dbt in its own venv.
# Project code is bind-mounted by docker-compose.yml, so edits need no rebuild.
FROM apache/airflow:3.3.2-python3.12

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless \
    && rm -rf /var/lib/apt/lists/*
# dbt's dependencies clash with Airflow's, so it gets an isolated virtualenv
RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-core>=1.9,<2" "dbt-postgres>=1.9,<2"
USER airflow

ENV PYTHONPATH=/opt/airflow \
    DBT_BIN=/opt/dbt-venv/bin/dbt
COPY infra/airflow-requirements.txt /requirements.txt
# the cache mount keeps downloads (pyspark is ~430 MB) between rebuilds
RUN --mount=type=cache,target=/home/airflow/.cache/pip,uid=50000 \
    pip install -r /requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.3.2/constraints-3.12.txt"
