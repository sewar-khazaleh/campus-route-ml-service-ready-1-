# Campus Route Runbook

## Local setup

1. Install Python 3.12+, Docker Desktop and Git.
2. In the repository root run `python -m pip install -r requirements-dev.txt`.
3. Train the model: `python -m training.train --data data/messages.csv --out models`.
4. Build and start: `docker compose up --build -d`.
5. Verify `http://localhost:8000/health`, `http://localhost:8000/ready`, and `http://localhost:8000/docs`.

## MLflow and promotion

- Track a run: `python -m training.track --data data/messages.csv --out models`.
- Open the local UI in another terminal: `mlflow ui --host 127.0.0.1 --port 5000`.
- Browse `http://127.0.0.1:5000`.
- Run the gate: `python -m training.promote`. It requires every department F1 >= 0.50 and either an initial macro F1 >= 0.65 or an improvement of at least 0.01 over the previous tracked run.

## Kubernetes with Minikube

1. Start Minikube: `minikube start`.
2. Ensure the image in `k8s/deployment.yaml` is available to the cluster. For a local image, run `minikube image load campus-route:local` after building it and temporarily set that image in the manifest.
3. Apply manifests: `kubectl apply -f k8s/namespace.yaml -f k8s/deployment.yaml -f k8s/service.yaml`.
4. Check: `kubectl -n campus-route get pods,svc` and `kubectl -n campus-route rollout status deployment/campus-route`.
5. Open service: `minikube service campus-route -n campus-route`.
6. Recovery demo: delete one pod with `kubectl -n campus-route delete pod <pod-name>` and verify a replacement becomes Ready.

## GitOps with Argo CD

1. Install Argo CD in the cluster using the official Argo CD installation procedure.
2. Apply `argocd/application.yaml` after confirming its repository URL and branch.
3. Check sync/health in Argo CD. The application watches the `k8s/` folder on `main`.
4. The CI workflow updates the deployment image tag to the commit SHA after a successful build, scan and push.

## Troubleshooting and rollback

- Pod `ImagePullBackOff`: verify GHCR package visibility and the image tag in `k8s/deployment.yaml`; configure an image pull secret if the package is private.
- Pod not Ready: inspect `kubectl -n campus-route describe pod <pod-name>` and `kubectl -n campus-route logs deployment/campus-route`.
- API health fails: confirm the model file is included in the image and `MODEL_PATH` points to `/app/models/model.joblib`.
- Roll back a GitOps image change with `git revert <commit-sha>` and push to `main`; Argo CD will reconcile the previous manifest.
- View CI failures in GitHub → Actions → the failed workflow run → failed job step.
