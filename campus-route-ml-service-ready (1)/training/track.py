"""Train Campus Route and record the run and model artifact in MLflow."""

import argparse
from pathlib import Path

import mlflow

from training.train import load_data, train


def run_tracking(data_path: str, out_dir: str, tracking_uri: str) -> dict:
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment("campus-route")
    df = load_data(data_path)
    with mlflow.start_run() as run:
        metrics = train(data_path, out_dir)
        mlflow.log_params({"model": "TF-IDF-char-ngram + LogisticRegression", "ngram_min": 2, "ngram_max": 4, "C": 10.0, "seed": 42, "rows": len(df)})
        mlflow.log_metrics({"accuracy": metrics["accuracy"], "macro_f1": metrics["macro_f1"]})
        for department, score in metrics["per_class_f1"].items():
            mlflow.log_metric(f"f1_{department}", score)
        mlflow.log_artifact(str(Path(out_dir) / "model.joblib"), artifact_path="model")
        mlflow.log_artifact(str(Path(out_dir) / "metrics.json"), artifact_path="metrics")
        (Path(out_dir) / "mlflow_run_id.txt").write_text(run.info.run_id)
        return metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/messages.csv")
    parser.add_argument("--out", default="models")
    parser.add_argument("--tracking-uri", default="file:./mlruns")
    args = parser.parse_args()
    print(run_tracking(args.data, args.out, args.tracking_uri))


if __name__ == "__main__":
    main()
