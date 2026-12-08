# Campus Route 🎓📨

[![Campus Route CI/CD](https://github.com/sewar-khazaleh/campus-route-ml-service-2026/actions/workflows/main.yml/badge.svg)](https://github.com/sewar-khazaleh/campus-route-ml-service-2026/actions/workflows/main.yml)

Students at JUST send questions to the wrong office all the time: a fees problem ends up at the
registration unit, a WiFi problem at student affairs. **Campus Route** is an ML service that reads a
student's message (Arabic, English or both) and routes it to the right department.

```
"دفعت الرسوم بس لسا طالع علي ذمة"   ->  finance   (Financial Department)
"Microsoft Teams says my account is not licensed"  ->  it_support
"hello"   ->  front_desk  (model not sure -> a human checks it)
```

AI381 Machine Learning Operations · Project Part 1 · Group 34

## Quick start (one command)

Requirements: Python 3.12 or 3.13, Docker, make.

```bash
make up
```

This creates a virtualenv, trains the model, builds the Docker image and runs it on
<http://localhost:8000>. Open <http://localhost:8000/docs> for the interactive API docs.

If your default `python3` is newer than 3.13, or port 8000 is already used, pick them yourself:

```bash
make up PYTHON=python3.13 PORT=8080
```

Try it:

```bash
curl -s -X POST localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "بدي اسجل مادة بس الشعبة مسكرة"}'
```

```json
{
  "department": "registration",
  "department_name": "Admission & Registration Unit (القبول والتسجيل)",
  "confidence": 0.91,
  "needs_review": false,
  "top_3": [
    {"department": "registration", "score": 0.91},
    {"department": "student_affairs", "score": 0.03},
    {"department": "library", "score": 0.02}
  ],
  "model_version": "20261124-101500"
}
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Liveness. 200 when the process is alive (also says if the model is loaded) |
| GET | `/ready` | Readiness. 200 only when the model is loaded, otherwise **503** |
| GET | `/departments` | The 6 departments + the fallback (`front_desk`) |
| POST | `/predict` | Body `{"text": "..."}` (1–1000 chars) → department, confidence, top 3 |

If the top confidence is below `CONFIDENCE_THRESHOLD` (default 0.35) the message is sent to
`front_desk` with `needs_review: true` instead of guessing. Sending a message to the wrong office
costs the student days, so we prefer "I'm not sure" over a wrong answer.

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `MODEL_PATH` | `models/model.joblib` (`/app/models/model.joblib` in Docker) | Where the trained model is |
| `CONFIDENCE_THRESHOLD` | `0.35` | Below this → `front_desk` |

## Model

- **Data:** `data/messages.csv`, 299 messages written by our group based on real questions students ask
  (about 50 per department, half Arabic / half English, Jordanian dialect included).
- **Pipeline:** text normalization (`app/text.py`) → TF-IDF on character n-grams (2–4) → Logistic Regression.
  Char n-grams handle dialect spelling differences ("مسكرة" / "مسكره") and mixed Arabic/English.
- **Evaluation:** stratified 80/20 split, seed 42. Main metric is **macro F1** because every department matters
  equally.

| Metric (test split) | Value |
|---|---|
| Accuracy | 0.78 |
| Macro F1 | 0.79 |
| 5-fold CV macro F1 | 0.77 |

Known weakness: overlapping topics, e.g. "the internet in the dorms is slow" could be `housing` or
`it_support`. More data would help.

Train manually:

```bash
make train          # writes models/model.joblib and models/metrics.json
```

## Development

```bash
make install        # virtualenv + dependencies
make test           # 25 tests (API, model, training, text cleaning)
make lint           # ruff
make run            # uvicorn with --reload on :8000
```

## Project structure

```
app/
  main.py          FastAPI app (create_app factory + endpoints)
  model.py         loads the model, makes the routing decision
  schemas.py       request/response validation (pydantic)
  config.py        settings from environment variables
  text.py          text normalization (shared by training and serving)
  departments.py   department list + fallback
training/
  train.py         train + evaluate + save model and metrics
data/messages.csv  labeled dataset
tests/             pytest tests (train a temp model, no files needed)
Dockerfile         multi-stage, non-root, healthcheck
Makefile           one-command workflows
docs/team-plan.md  who does what + interfaces between parts
```

## Docker

- Multi-stage build (same pattern as Lab 2): the builder stage builds wheels, the runtime stage installs from those wheels with `--no-index` and only copies `app/` and the model.
- Base image pinned by exact version **and digest** (`python:3.12.13-slim-bookworm@sha256:...`, same as Lab 2), pinned dependency versions, `requirements.txt` copied first for layer caching.
- `apt-get upgrade` in the runtime stage to pick up OS security fixes (fewer findings in the Trivy scan).
- Runs as non-root user **10001:10001**, app files owned by that user (`COPY --chown`), `HEALTHCHECK` on `/health`, exec-form `CMD`.
- `.dockerignore` keeps tests, training code, data and `.git` out of the image.
- The image does **not** train. It copies `models/model.joblib`, which comes from `make train` locally or from
  the promotion gate in CI. This way we ship exactly the model that passed the gate.

## CI / CD, MLflow and GitOps

GitHub Actions is configured in `.github/workflows/main.yml`. Pull requests run Ruff, Pytest, model training, MLflow tracking and the promotion gate. A push to `main` then builds the Docker image, scans it with Trivy, and publishes it to GitHub Container Registry (GHCR) with the full commit SHA. After a successful push, the workflow updates `k8s/deployment.yaml` with that image tag; Argo CD can reconcile the change from Git.

MLflow runs are stored locally in `mlruns/` for development. The CI workflow caches this directory between successful runs so the promotion gate can compare the candidate against the previous tracked run. The gate requires every department F1 to be at least 0.50 and requires macro F1 to improve by at least 0.01 over the previous run. The first tracked model must reach macro F1 of at least 0.65.

### Run MLflow locally

```bash
python -m training.track --data data/messages.csv --out models
python -m training.promote
mlflow ui --host 127.0.0.1 --port 5000
```

Open `http://127.0.0.1:5000` to inspect experiments.

### Kubernetes / GitOps

Kubernetes manifests are in `k8s/`; the Argo CD Application is in `argocd/application.yaml`. See [docs/runbook.md](docs/runbook.md) for deployment, verification, recovery and rollback steps.

### Project documentation

- [Architecture](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Cost estimate](COST.md)
- [Branch protection](docs/branch-protection.md)

## Team

| Member | Part |
|---|---|
| _name_ | Model + FastAPI service + tests + Dockerfile |
| _name_ | CI pipeline + security scan + image push + architecture diagram |
| _name_ | MLflow tracking + promotion gate + COST.md |
| _name_ | Kubernetes / minikube + GitOps + runbook |
