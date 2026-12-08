"""Loads the trained model and turns a message into a routing decision."""

from pathlib import Path

import joblib

from app.departments import DEPARTMENTS, FALLBACK_DEPARTMENT


class ModelNotLoadedError(RuntimeError):
    pass


class RouterModel:
    def __init__(self, model_path: str, confidence_threshold: float):
        self.model_path = Path(model_path)
        self.confidence_threshold = confidence_threshold
        self.pipeline = None
        self.version = None

    @property
    def is_loaded(self) -> bool:
        return self.pipeline is not None

    def load(self) -> None:
        if not self.model_path.exists():
            raise ModelNotLoadedError(f"Model file not found: {self.model_path}")
        bundle = joblib.load(self.model_path)
        self.pipeline = bundle["pipeline"]
        self.version = bundle["version"]

    def predict(self, text: str) -> dict:
        if not self.is_loaded:
            raise ModelNotLoadedError("Model is not loaded")

        probs = self.pipeline.predict_proba([text])[0]
        classes = self.pipeline.classes_

        # sort departments from most to least likely
        ranked = sorted(zip(classes, probs, strict=True), key=lambda pair: pair[1], reverse=True)
        best_label, best_prob = ranked[0]

        needs_review = best_prob < self.confidence_threshold
        department = FALLBACK_DEPARTMENT if needs_review else best_label

        return {
            "department": department,
            "department_name": DEPARTMENTS.get(department, "Student Services Front Desk"),
            "confidence": round(float(best_prob), 4),
            "needs_review": bool(needs_review),
            "top_3": [{"department": lbl, "score": round(float(p), 4)} for lbl, p in ranked[:3]],
            "model_version": self.version,
        }
