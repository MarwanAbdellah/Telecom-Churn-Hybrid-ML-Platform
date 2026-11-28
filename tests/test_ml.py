import pytest

from src.core import model_service
from src.core.config import CATEGORICAL, NUMERIC
from src.core.model_service import risk_level
from src.pipelines.training.check_gold import check_gold
from src.pipelines.training.data import split
from src.pipelines.training.feature_selection import compare
from tests.conftest import SELECTED


def test_check_gold_accepts_valid_and_rejects_duplicates(gold_df):
    assert check_gold(gold_df)["rows"] == len(gold_df)
    with pytest.raises(ValueError, match="not unique"):
        check_gold(gold_df.assign(customer_id=1))


def test_feature_selection_uses_training_split_only(gold_df):
    train, test = split(gold_df)
    summary = compare(train, cv_folds=3)
    assert summary["train_rows"] == len(train)
    assert "training split only" in summary["evaluated_on"]
    assert set(summary["methods"]) == {"all_numeric", "filter", "wrapper", "embedded"}
    assert summary["best_method"] in {"filter", "wrapper", "embedded"}
    assert set(summary["selected_numeric"]) <= set(NUMERIC)


def test_split_is_reproducible_and_disjoint(gold_df):
    train_a, test_a = split(gold_df)
    train_b, test_b = split(gold_df)
    assert train_a.index.equals(train_b.index) and test_a.index.equals(test_b.index)
    assert not set(train_a.index) & set(test_a.index)


def test_saved_model_uses_only_selected_features(saved_model):
    assert saved_model["features"] == CATEGORICAL + SELECTED
    assert "roc_auc" in saved_model["final_model"]
    assert "roc_auc" in saved_model["baseline_all_12_features"]


def test_predict_with_only_selected_features(saved_model):
    record = {
        "region": "Cairo",
        "plan_type": "Basic",
        "contract_type": "Monthly",
        "tenure_months": 3,
        "autopay": 0,
        "support_calls_30d": 4,
        "late_payments_30d": 2,
    }
    result = model_service.predict_one(record)
    assert 0 <= result["churn_probability"] <= 1
    assert result["risk_level"] == risk_level(result["churn_probability"])
    assert result["model_version"] == saved_model["model_version"]


def test_predict_rejects_missing_model_feature(saved_model):
    with pytest.raises(model_service.MissingFeaturesError, match="tenure_months"):
        model_service.predict_one({"region": "Cairo", "plan_type": "Basic"})


@pytest.mark.parametrize(
    "probability,level",
    [(0.0, "Low"), (0.29, "Low"), (0.30, "Medium"), (0.69, "Medium"), (0.70, "High")],
)
def test_risk_level_contract(probability, level):
    assert risk_level(probability) == level
