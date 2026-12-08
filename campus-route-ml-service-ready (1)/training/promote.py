"""Apply a promotion gate against the previous tracked MLflow run."""

import argparse
import json
from pathlib import Path

import mlflow
from mlflow.tracking import MlflowClient

MIN_CLASS_F1 = 0.50
MIN_IMPROVEMENT = 0.01


def promote(metrics_path: str = "models/metrics.json", run_id_path: str = "models/mlflow_run_id.txt", tracking_uri: str = "file:./mlruns") -> dict:
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment = client.get_experiment_by_name("campus-route")
    if experiment is None:
        raise SystemExit("Promotion rejected: MLflow experiment 'campus-route' was not found")
    current_id = Path(run_id_path).read_text().strip()
    runs = client.search_runs([experiment.experiment_id], order_by=["attributes.start_time DESC"], max_results=100)
    previous = next((run for run in runs if run.info.run_id != current_id and "macro_f1" in run.data.metrics), None)
    candidate = json.loads(Path(metrics_path).read_text())
    weak = {name: score for name, score in candidate["per_class_f1"].items() if score < MIN_CLASS_F1}
    if weak:
        raise SystemExit(f"Promotion rejected: department F1 below {MIN_CLASS_F1}: {weak}")
    if previous:
        required = previous.data.metrics["macro_f1"] + MIN_IMPROVEMENT
        if candidate["macro_f1"] < required:
            raise SystemExit(f"Promotion rejected: macro F1 {candidate['macro_f1']}; previous run requires at least {required:.4f}")
    elif candidate["macro_f1"] < 0.65:
        raise SystemExit("Promotion rejected: initial model macro F1 must be at least 0.65")
    Path("models/promoted.json").write_text(json.dumps({"run_id": current_id, "macro_f1": candidate["macro_f1"], "status": "promoted"}, indent=2))
    print(f"Promotion approved for MLflow run {current_id}; macro_f1={candidate['macro_f1']}")
    return candidate


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrics", default="models/metrics.json")
    parser.add_argument("--run-id", default="models/mlflow_run_id.txt")
    parser.add_argument("--tracking-uri", default="file:./mlruns")
    args = parser.parse_args()
    promote(args.metrics, args.run_id, args.tracking_uri)


if __name__ == "__main__":
    main()
