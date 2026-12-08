import pytest

from app.departments import DEPARTMENTS, FALLBACK_DEPARTMENT
from app.model import ModelNotLoadedError, RouterModel


def test_load_missing_file_raises(tmp_path):
    model = RouterModel(str(tmp_path / "nope.joblib"), confidence_threshold=0.3)
    with pytest.raises(ModelNotLoadedError):
        model.load()
    assert model.is_loaded is False


def test_predict_returns_known_department_and_sorted_top3(trained_model):
    model = RouterModel(str(trained_model["path"]), confidence_threshold=0.0)
    model.load()
    result = model.predict("I need to pay my tuition fees")

    assert result["department"] in DEPARTMENTS
    scores = [item["score"] for item in result["top_3"]]
    assert len(scores) == 3
    assert scores == sorted(scores, reverse=True)
    assert result["confidence"] == scores[0]


def test_low_confidence_goes_to_front_desk(trained_model):
    # threshold 1.0 -> no prediction is ever confident enough
    model = RouterModel(str(trained_model["path"]), confidence_threshold=1.0)
    model.load()
    result = model.predict("hello")
    assert result["needs_review"] is True
    assert result["department"] == FALLBACK_DEPARTMENT
