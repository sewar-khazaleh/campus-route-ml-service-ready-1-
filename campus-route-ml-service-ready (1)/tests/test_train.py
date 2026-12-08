import json

import pandas as pd
import pytest

from training.train import load_data, train

from .conftest import DATA_PATH


def test_load_data_rejects_missing_columns(tmp_path):
    bad_csv = tmp_path / "bad.csv"
    pd.DataFrame({"message": ["hello"], "label": ["finance"]}).to_csv(bad_csv, index=False)
    with pytest.raises(ValueError, match="missing columns"):
        load_data(bad_csv)


def test_load_data_rejects_unknown_department(tmp_path):
    bad_csv = tmp_path / "bad.csv"
    pd.DataFrame({"text": ["hello"], "department": ["cafeteria"]}).to_csv(bad_csv, index=False)
    with pytest.raises(ValueError, match="Unknown departments"):
        load_data(bad_csv)


def test_load_data_drops_empty_and_duplicate_rows(tmp_path):
    csv = tmp_path / "data.csv"
    pd.DataFrame(
        {
            "text": ["wifi is down", "wifi is down", "   ", None],
            "department": ["it_support", "it_support", "finance", "finance"],
        }
    ).to_csv(csv, index=False)
    df = load_data(csv)
    assert len(df) == 1


def test_training_writes_model_and_metrics(trained_model):
    assert trained_model["path"].exists()
    saved = json.loads((trained_model["dir"] / "metrics.json").read_text())
    for key in ["accuracy", "macro_f1", "per_class_f1", "model_version"]:
        assert key in saved


def test_model_quality_is_above_minimum(trained_model):
    # sanity check: much better than random guessing (1/6 = 0.17)
    assert trained_model["metrics"]["macro_f1"] >= 0.65


def test_training_is_reproducible(tmp_path):
    first = train(DATA_PATH, tmp_path / "a", seed=7)
    second = train(DATA_PATH, tmp_path / "b", seed=7)
    assert first["macro_f1"] == second["macro_f1"]
    assert first["per_class_f1"] == second["per_class_f1"]
