# Team plan — Campus Route (Group 34)

Deadline: **Sat 12 Dec 2026, 11:59 PM** (extended by one week). Late work is not accepted.
Grade = group part 60% (same for everyone, graded from `main` at the deadline) + own video 40%.

## Who does what

Each part maps to one rubric criterion, so everyone owns something that is graded and has their own
commits to show in Checkpoint 1 of the video.

| # | Member | Owns | Rubric criterion | Main files |
|---|---|---|---|---|
| 1 | _name_ | ML model, FastAPI service, ≥10 tests, Dockerfile, README | Engineering quality (30) | `app/`, `training/train.py`, `tests/`, `Dockerfile`, `Makefile`, `README.md` |
| 2 | _name_ | CI: lint + tests + **security scan** + image push, branch protection, architecture diagram | Automation (25), part + Docs | `.github/workflows/ci.yml`, `docs/architecture.md` |
| 3 | _name_ | **MLflow** tracking + **promotion gate**, COST.md | Automation (25), part + Docs & cost | `training/track.py`, `training/promote.py`, `COST.md` |
| 4 | _name_ | **minikube** deployment, manifests in Git (**GitOps**), probes, resources, pod-failure recovery, runbook | Deployment & reliability (25) + Docs | `k8s/`, `argocd/`, `docs/runbook.md` |

Shared: everyone writes the runbook section and the README section for their own part, and everyone reviews
at least one PR from each other member.

Status: **Member 1 part is done** (25 tests passing, Docker image builds, runs as non-root and is healthy).

Checkpoint 2 of the video (explaining another member's component). Suggested pairs, so every part gets explained:

| Member | Explains the component of |
|---|---|
| 1 | 3 (MLflow + gate, it uses the model) |
| 2 | 4 (deployment, it uses the image CI pushes) |
| 3 | 1 (service + model) |
| 4 | 2 (CI pipeline) |

## Interfaces (what each part can rely on)

These are the contracts between the parts. If you need to change one, open a PR and tag the owner.

### From Member 1 (service) to everyone

- **Training:** `python -m training.train --data data/messages.csv --out models`
  - writes `models/model.joblib` and `models/metrics.json`
  - `training.train.train(data_path, out_dir, seed)` **returns the metrics dict**:
    `accuracy`, `macro_f1`, `per_class_f1` (dict per department), `n_train`, `n_test`, `model_version`
- **Tests:** `pytest` (needs `pip install -r requirements-dev.txt`). The tests train their own temp model, so CI
  does not need a model file to run them.
- **Docker:** `docker build .` needs `models/model.joblib` to exist (run training/gate first).
  The image listens on **port 8000** and runs as **UID 10001**.
- **Endpoints for Kubernetes:**
  - liveness probe → `GET /health` (200 while the process is alive)
  - readiness probe → `GET /ready` (503 until the model is loaded)
  - model load takes under 1 s; an `initialDelaySeconds` of 5 is enough
- **Env vars:** `MODEL_PATH`, `CONFIDENCE_THRESHOLD`
- **Measured:** model file ~370 KB, ~150 MB RAM for Python + model (plus FastAPI/uvicorn, so plan ~200 MB per pod),
  ~0.5 ms per prediction. Use this for requests/limits and COST.md.

### Member 2 — CI (`.github/workflows/ci.yml`)

Suggested jobs, in order, on every PR and push to `main`:

1. `lint` → `ruff check .`
2. `test` → `pytest`
3. `train-and-gate` → `python -m training.train` then Member 3's `python -m training.promote` (fails the job if the new
   model is not better)
4. `build-scan-push` (only on `main`) → `docker build`, **Trivy** scan (fail on CRITICAL/HIGH),
   push to **GHCR** `ghcr.io/<org>/campus-route:<git-sha>`
5. GitOps step → update the image tag in `k8s/deployment.yaml` and commit it (or Argo CD Image Updater)

Milestone: **green CI on main** (Topic 6). Turn on branch protection: PR + 1 review + CI green.

### Member 3 — MLflow + promotion gate

- Wrap `train()`: `mlflow.log_params(...)` (ngram_range, C, seed, data size), `mlflow.log_metrics(...)`,
  `mlflow.log_artifact("models/model.joblib")`, register the model as `campus-route`.
- Gate (`training/promote.py`): promote the new model **only if** `macro_f1` is higher than the current
  production model (e.g. by ≥ 0.01) **and** no department F1 is below 0.5. Otherwise exit code 1 → CI stops,
  nothing is pushed.
- Lab 2 already uses a **champion** file (`champion.json`) next to the model and an MLflow server on port 5001.
  Follow the same pattern here so the gate looks like what we did in the lab.
- Good experiment ideas to log: `ngram_range` (2,4) vs (3,5), `C` 5/10/30. In our tests these all give
  CV macro F1 between 0.76 and 0.78.
- COST.md: minikube is free locally; also estimate the same setup on a small cloud cluster (per month).
  Use the measured numbers above (~200 MB RAM per pod, ~0.5 ms per prediction).

### Member 4 — minikube + GitOps

- `k8s/deployment.yaml`: 2 replicas, `/health` liveness, `/ready` readiness, `resources`
  (e.g. requests 100m CPU / 256Mi, limits 500m / 512Mi), `securityContext.runAsNonRoot: true`, `runAsUser: 10001`.
- `k8s/service.yaml` (NodePort or `minikube service`), optional HPA.
- Argo CD `Application` that syncs `k8s/` from `main` → that is the GitOps part.
- Demo for the rubric: `kubectl delete pod <one-pod>` → a new pod comes up and the Service keeps answering.
- Runbook: deploy, rollback (`git revert` the tag bump → Argo CD syncs the old image), common problems.
  Collect the sections the others write for their parts.

## How we work

- Branch per task: `feat/api-tests`, `ci/trivy`, `mlflow/gate`, `k8s/probes` …
- **Small PRs**, at least 1 review from another member before merging to `main`.
- Commit messages say what changed: `add /ready endpoint for k8s readiness probe`, not `update`.
- Never push straight to `main` after branch protection is on.

## Timeline (deadline Sat 12 Dec)

| Date | Goal |
|---|---|
| Sun 6 Dec | ✅ Member 1: service + tests + Dockerfile on `main`. Everyone added to the repo and starts |
| Tue 8 Dec | Member 2: green CI on `main` (lint + tests + Trivy + push to GHCR) |
| Wed 9 Dec | Member 3: MLflow + gate running in CI · Member 4: running on minikube with Argo CD |
| Thu 10 Dec | README sections, runbook, architecture diagram, COST.md finished |
| Fri 11 Dec | Full rehearsal from a clean clone: `make up`, deploy, kill a pod, rollback. Everyone records their video (6–8 min) |
| Sat 12 Dec | Check the repo link on e-learning; repo shared with `talomari@just.edu.jo`; everyone uploads their video on Teams + fills the self-check |
