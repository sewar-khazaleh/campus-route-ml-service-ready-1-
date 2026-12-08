"""Train the Campus Route message classifier.

Usage:
    python -m training.train --data data/messages.csv --out models

Output (inside --out):
    model.joblib   -> the trained pipeline + version, loaded by the API
    metrics.json   -> accuracy, macro F1 and per-class F1 on the test split

train() also returns the metrics dict so the MLflow step can log it
and the promotion gate can compare it with the current production model.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.departments import DEPARTMENTS
from app.text import normalize_text

REQUIRED_COLUMNS = {"text", "department"}


def load_data(path: str | Path) -> pd.DataFrame:
    """Read the CSV and do basic cleaning / validation."""
    df = pd.read_csv(path)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing columns: {sorted(missing)}")

    df = df.dropna(subset=["text", "department"])
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"] != ""]
    df = df.drop_duplicates(subset=["text"])

    unknown = set(df["department"]) - set(DEPARTMENTS)
    if unknown:
        raise ValueError(f"Unknown departments in data: {sorted(unknown)}")

    return df.reset_index(drop=True)


def build_pipeline(seed: int = 42) -> Pipeline:
    """TF-IDF on character n-grams + Logistic Regression.

    Why char n-grams: the messages mix Arabic (often dialect, with spelling
    differences) and English. Char n-grams handle small spelling changes
    like "مسكرة" / "مسكره" much better than whole words.
    """
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=normalize_text,
                    analyzer="char_wb",
                    ngram_range=(2, 4),
                    sublinear_tf=True,
                    min_df=1,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=10.0,
                    max_iter=2000,
                    class_weight="balanced",
                    random_state=seed,
                ),
            ),
        ]
    )


def evaluate(pipeline: Pipeline, x_test, y_test) -> dict:
    preds = pipeline.predict(x_test)
    labels = sorted(DEPARTMENTS)
    per_class = f1_score(y_test, preds, labels=labels, average=None, zero_division=0)
    return {
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "macro_f1": round(float(f1_score(y_test, preds, average="macro")), 4),
        "per_class_f1": {lbl: round(float(s), 4) for lbl, s in zip(labels, per_class, strict=True)},
    }


def train(data_path: str | Path, out_dir: str | Path, seed: int = 42, test_size: float = 0.2) -> dict:
    df = load_data(data_path)

    x_train, x_test, y_train, y_test = train_test_split(
        df["text"],
        df["department"],
        test_size=test_size,
        random_state=seed,
        stratify=df["department"],  # keep the same class balance in train and test
    )

    pipeline = build_pipeline(seed)
    pipeline.fit(x_train, y_train)

    metrics = evaluate(pipeline, x_test, y_test)
    metrics["n_train"] = int(len(x_train))
    metrics["n_test"] = int(len(x_test))

    version = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    metrics["model_version"] = version

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "version": version}, out_dir / "model.joblib")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))

    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the Campus Route classifier")
    parser.add_argument("--data", default="data/messages.csv")
    parser.add_argument("--out", default="models")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    metrics = train(args.data, args.out, seed=args.seed)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
