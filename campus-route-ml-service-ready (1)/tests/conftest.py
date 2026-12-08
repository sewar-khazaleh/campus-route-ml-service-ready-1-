"""Shared test fixtures.

We train a fresh model once per test session into a temp folder,
so the tests never depend on a models/ folder existing on the machine (or in CI).
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from training.train import train

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "messages.csv"


@pytest.fixture(scope="session")
def trained_model(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("model")
    metrics = train(DATA_PATH, out_dir, seed=42)
    return {"path": out_dir / "model.joblib", "dir": out_dir, "metrics": metrics}


@pytest.fixture()
def client(trained_model):
    app = create_app(Settings(model_path=str(trained_model["path"])))
    # "with" runs the lifespan, which loads the model
    with TestClient(app) as test_client:
        yield test_client
