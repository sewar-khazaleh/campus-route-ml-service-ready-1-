# Campus Route — Cost Estimate

## Local development / demonstration

| Item | Estimated monthly cost | Assumption |
|---|---:|---|
| Minikube | $0 | Runs on an existing student laptop; electricity and internet excluded. |
| Docker Desktop | $0 | Personal/educational use subject to Docker licensing terms. |
| GitHub Actions | $0 within allowance | Public repository and included GitHub-hosted runner allowance; usage beyond allowance may be billed. |
| GHCR | $0 within allowance | Small demonstration image; storage and transfer allowances depend on GitHub plan. |
| MLflow | $0 | Local file-based tracking on the laptop / CI cache; no managed tracking server. |

## Illustrative small cloud deployment

This is a planning estimate, not a live quote. Assumes one small Kubernetes worker, two application replicas requesting 256 MiB each, a small persistent volume, and modest student-project traffic in a low-cost region. A realistic planning range is approximately **$50–$120 per month**, before taxes, data egress, support, backups and discounts. Actual cost depends heavily on provider, region, uptime, node size and load balancer pricing.

## Resource assumptions

- Application request per pod: 100m CPU and 256 MiB memory.
- Application limit per pod: 500m CPU and 512 MiB memory.
- Two replicas are configured for basic availability.
- Local Minikube is the intended demonstration target; the cloud range is only a comparison.

To estimate a real deployment, select a cloud provider/region and use its official pricing calculator with the assumptions above.
