"""Settings come from environment variables so the same Docker image
can run locally, in CI and on Kubernetes without code changes."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    model_path: str = "models/model.joblib"
    # below this confidence the message is sent to the front desk instead
    confidence_threshold: float = 0.35


def get_settings() -> Settings:
    return Settings(
        model_path=os.getenv("MODEL_PATH", Settings.model_path),
        confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", Settings.confidence_threshold)),
    )
