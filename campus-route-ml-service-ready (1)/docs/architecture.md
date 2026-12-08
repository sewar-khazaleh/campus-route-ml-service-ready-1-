# Campus Route — System Architecture

## Overview

Campus Route is a small text-classification service. A student or another API client sends a message to the FastAPI application. The application normalizes the text, passes it to the trained TF-IDF and Logistic Regression pipeline, and returns the predicted university department with a confidence score. If the confidence is below the configured threshold, the request is sent to the front desk for human review.

## Application flow

```mermaid
flowchart TD
    A[Student / API client] -->|POST /predict| B[FastAPI application]
    B --> C[Request validation]
    C --> D[Text normalization]
    D --> E[TF-IDF character n-grams]
    E --> F[Logistic Regression model]
    F --> G{Confidence >= threshold?}
    G -->|Yes| H[Predicted department]
    G -->|No| I[Front desk / needs review]
    H --> J[JSON response]
    I --> J
```

The training code reads the labeled CSV dataset, creates a stratified train/test split, trains the same text-classification pipeline, evaluates it, and writes `model.joblib` and `metrics.json` to the selected output directory.

## Continuous integration flow

```mermaid
flowchart TD
    A[Pull request or push to main] --> B[GitHub Actions]
    B --> C[Ruff lint]
    B --> D[Pytest]
    C --> E[Train candidate model]
    D --> E
    E --> F[Promotion gate when Member 3 module is merged]
    F --> G{Push to main?}
    G -->|No| H[CI checks complete]
    G -->|Yes| I[Build Docker image]
    I --> J[Trivy vulnerability scan]
    J --> K[Publish image to GHCR]
```

## CI jobs

1. **Lint:** installs the development requirements and runs `ruff check .`.
2. **Test:** runs the repository test suite with `pytest`.
3. **Train and gate:** trains a candidate model from `data/messages.csv`. The workflow runs `training.promote` once Member 3 adds that module. Until then, it reports a warning so the team can merge the two parts in sequence.
4. **Build, scan and publish:** runs only after a push to `main`. It downloads the trained model artifact, builds the Docker image, scans OS and library vulnerabilities with Trivy, and publishes the image to GHCR only if the scan succeeds.

## Security and permissions

- Pull requests run validation and training but do not publish container images.
- The publishing job has `packages: write`; other jobs use read-only repository permissions.
- GHCR login uses the temporary `GITHUB_TOKEN` supplied by GitHub Actions. No personal access token is stored in the repository.
- The published image is tagged with the full Git commit SHA so the source revision can be identified.
- Trivy is configured to fail the publishing job when fixed or unfixed CRITICAL/HIGH findings are reported, while `ignore-unfixed` skips vulnerabilities without an available fix.

## Runtime endpoints

- `GET /health`: liveness endpoint.
- `GET /ready`: readiness endpoint; returns an unavailable response until the model is loaded.
- `GET /departments`: lists supported departments and the fallback department.
- `POST /predict`: classifies a student message.

The FastAPI service, model, training code and Dockerfile are maintained by Member 1. MLflow tracking and the promotion-gate implementation belong to Member 3. Kubernetes deployment and GitOps belong to Member 4.

## Deployment and GitOps flow

```mermaid
flowchart TD
    A[Push to main] --> B[GitHub Actions]
    B --> C[Ruff and Pytest]
    C --> D[Train candidate]
    D --> E[MLflow tracking]
    E --> F[Promotion gate]
    F --> G[Docker build]
    G --> H[Trivy scan]
    H --> I[Push SHA-tagged image to GHCR]
    I --> J[Update image tag in k8s/deployment.yaml]
    J --> K[Argo CD detects Git change]
    K --> L[Minikube / Kubernetes deployment]
```

## Kubernetes reliability

The deployment uses two replicas, non-root UID 10001, a read-only root filesystem, dropped Linux capabilities, CPU/memory requests and limits, and HTTP liveness/readiness probes. The Service exposes port 8000 through NodePort 30080 for local Minikube demonstrations.
