import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_ready_ok_when_model_loaded(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["model_version"]


def test_ready_and_predict_return_503_without_model(tmp_path):
    app = create_app(Settings(model_path=str(tmp_path / "missing.joblib")))
    with TestClient(app) as no_model_client:
        # the process is alive...
        assert no_model_client.get("/health").status_code == 200
        # ...but it must not receive traffic
        assert no_model_client.get("/ready").status_code == 503
        assert no_model_client.post("/predict", json={"text": "wifi is down"}).status_code == 503


@pytest.mark.parametrize(
    "text, expected",
    [
        ("I paid my tuition but the portal still shows I owe money", "finance"),
        ("نسيت كلمة السر تبعت الايميل الجامعي", "it_support"),
        ("المكيف بالغرفة خربان بالسكن", "housing"),
        ("I want to renew the book I borrowed from the library", "library"),
    ],
)
def test_predict_routes_to_correct_department(client, text, expected):
    response = client.post("/predict", json={"text": text})
    assert response.status_code == 200
    assert response.json()["department"] == expected


def test_predict_response_has_all_fields(client):
    body = client.post("/predict", json={"text": "how do I join a student club?"}).json()
    for field in ["department", "department_name", "confidence", "needs_review", "top_3", "model_version"]:
        assert field in body
    assert 0.0 <= body["confidence"] <= 1.0


@pytest.mark.parametrize("payload", [{"text": ""}, {"text": "     "}, {}, {"text": "a" * 1001}])
def test_predict_rejects_bad_input(client, payload):
    assert client.post("/predict", json=payload).status_code == 422


def test_departments_endpoint_lists_all(client):
    body = client.get("/departments").json()
    assert len(body["departments"]) == 6
    assert body["fallback"] == "front_desk"
