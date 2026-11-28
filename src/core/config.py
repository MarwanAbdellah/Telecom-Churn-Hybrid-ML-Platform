"""Shared settings: paths, feature names, database and Kafka connection."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(os.getenv("PROJECT_DIR", Path(__file__).resolve().parents[2]))
DATA_DIR = ROOT / "data"
SOURCE_DIR = DATA_DIR / "source"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
CHECKPOINT_DIR = DATA_DIR / "checkpoints"

ARTIFACTS_DIR = ROOT / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "churn_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
SELECTION_PATH = ARTIFACTS_DIR / "feature_selection.json"

CATEGORICAL = ["region", "plan_type", "contract_type"]
NUMERIC = [
    "age",
    "tenure_months",
    "monthly_fee",
    "autopay",
    "avg_daily_minutes",
    "avg_daily_data_gb",
    "support_calls_30d",
    "late_payments_30d",
    "days_since_last_activity",
]
FEATURES = CATEGORICAL + NUMERIC
TARGET = "churned"

REGIONS = ["Cairo", "Alex", "Delta", "UpperEgypt"]
PLAN_TYPES = ["Basic", "Plus", "Premium"]
CONTRACT_TYPES = ["Monthly", "Annual"]
EVENT_TYPES = ["usage", "support", "late_payment"]

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

TEST_SIZE = float(os.getenv("TEST_SIZE", "0.2"))
RANDOM_STATE = int(os.getenv("RANDOM_STATE", "42"))

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5433"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "telco")
POSTGRES_USER = os.getenv("POSTGRES_USER", "demo")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "demo")
DATABASE_URL = (
    f"postgresql+psycopg2://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)
JDBC_URL = f"jdbc:postgresql://{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9094")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "telco.activity.raw")
KAFKA_PARTITIONS = int(os.getenv("KAFKA_PARTITIONS", "3"))
KAFKA_STARTING_OFFSETS = os.getenv("KAFKA_STARTING_OFFSETS", "earliest")

SPARK_MASTER = os.getenv("SPARK_MASTER", "local[*]")
SPARK_DRIVER_MEMORY = os.getenv("SPARK_DRIVER_MEMORY", "2g")
SPARK_POSTGRES_PACKAGE = os.getenv(
    "SPARK_POSTGRES_PACKAGE", "org.postgresql:postgresql:42.7.4"
)
# None -> derived from the installed pyspark, so the connector always matches it
SPARK_KAFKA_PACKAGE = os.getenv("SPARK_KAFKA_PACKAGE")
STREAM_TRIGGER = os.getenv("STREAM_TRIGGER", "5 seconds")

SCORING_INTERVAL = int(os.getenv("SCORING_INTERVAL", "15"))

API_URL = os.getenv("API_URL", "http://localhost:8000")
