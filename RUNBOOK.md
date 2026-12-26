# Churn API runbook

Run the examples from the repository root. The shell blocks use Bash. On Windows, the course recommends Ubuntu under WSL2 with Docker integration. Install Docker, Minikube, kubectl, and Python 3.12.

## 1. Verify a local build

```bash
docker compose up --build -d
python scripts/smoke.py
docker compose down
```

The smoke check requires `/health` to say the model loaded and verifies that `/predict` returns a label and a probability. If it fails, run `docker compose logs api` before stopping the container.

## 2. Deploy locally to Minikube

Use this path to check the manifests and pod recovery before a registry image is available. Use a distinct profile to avoid modifying another cluster.

```bash
minikube start -p ai381 --driver=docker --cpus=2 --memory=4096
docker build -t ai381-churn-api:local .
minikube -p ai381 image load ai381-churn-api:local
kubectl --context ai381 create namespace churn --dry-run=client -o yaml |
  kubectl --context ai381 apply -f -
kubectl --context ai381 apply -k deploy/local
kubectl --context ai381 -n churn rollout status deploy/churn-api --timeout=180s
kubectl --context ai381 -n churn get pods,svc
kubectl --context ai381 -n churn port-forward svc/churn-api 8000:80
```

Run `python scripts/smoke.py` in a second terminal. After rebuilding the local tag, load it again, run `kubectl --context ai381 -n churn rollout restart deploy/churn-api`, and wait for the new pod. This demonstration overlay uses a local image. Use the GitOps path below for releases.

## 3. Publish and promote a GitOps release

1. Confirm that the GitHub Actions run for `main` passed Ruff, pytest, Bandit, the image smoke check and Trivy. Open the run summary and copy the full SHA tag it published.
2. The GHCR repository is derived from the GitHub owner and repository name. If the package requires authentication, provision a read-only registry credential through Kubernetes using the team's approved secret store. Reference that secret from the `churn` namespace's default ServiceAccount via `imagePullSecrets`. Keep credentials out of Git and logs. Public packages can be pulled without credentials.
3. Update `deploy/registry/kustomization.yaml` to the published SHA in a reviewed commit. The first bootstrap can use the `main` tag published by CI. Subsequent rollouts and rollbacks use explicit SHA tags.
4. Install Argo CD on the Minikube profile and create the Application. Use this path after the manifests have reached the Git revision Argo CD watches.

```bash
kubectl --context ai381 create namespace argocd --dry-run=client -o yaml |
  kubectl --context ai381 apply -f -
kubectl --context ai381 -n argocd apply --server-side -f \
  https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml
kubectl --context ai381 -n argocd rollout status deploy/argocd-server --timeout=300s
kubectl --context ai381 apply -f gitops/application.yaml
kubectl --context ai381 -n argocd get application churn-api -w
```

Wait for `Synced` and `Healthy`, then stop the watch with Ctrl+C. Verify the image and deployment, then run the smoke check through a port-forward again. The Argo CD Application watches `deploy/registry` on `main`. When using a fork or mirror, update its `repoURL` and the registry overlay's image name to match. Use one overlay at a time for the `churn` namespace.

```bash
kubectl --context ai381 -n argocd get application churn-api \
  -o jsonpath='{.status.sync.revision}{"\n"}'
kubectl --context ai381 -n churn rollout status deploy/churn-api --timeout=180s
kubectl --context ai381 -n churn get deployment churn-api \
  -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
```

## 4. Monitor, recover, and roll back

- **Pipeline fails.** Open the failed job, identify the check, and fix the change in a pull request. The release job depends on passing source checks. The upload step runs only after the image smoke check and scan pass.
- **ImagePullBackOff.** Check the exact image name and tag in GHCR. Confirm that private-image pull credentials exist in the workload namespace and the ServiceAccount references them.
- **Pod failing or not ready.** Run `kubectl --context ai381 -n churn describe pod <pod>` and `kubectl --context ai381 -n churn logs deploy/churn-api`. Look for an incompatible model artifact, a missing file, a failed probe, or memory pressure. Use `logs <pod> --previous` after a crash.
- **Pod recovery demo.** In the dedicated demo namespace, identify the API pod with `kubectl --context ai381 -n churn get pods`, then delete that one pod. The Deployment should recreate it. Wait for readiness and repeat the smoke check. Restart port forwarding if the original pod was replaced. A one-replica demo may briefly be unavailable during a pod failure.
- **Bad GitOps release.** Revert the commit that changed the image tag and merge the revert into `main`. Argo CD should sync the previous image. Check the revision, inspect the image reference, and test both endpoints. Keep the prior GHCR image available. Direct changes to the Deployment are subject to Argo CD self-healing.
- **Stop demo resources.** Use `minikube stop -p ai381`. This preserves the profile for the next demo.

The service has startup, readiness, and liveness checks. Readiness tells the Service when a pod can receive requests. Liveness lets Kubernetes restart an unhealthy container. Startup gives the model time to load before the other checks begin.

## Part 2 assistant on Minikube

Use Bash, Docker, Minikube, Python 3.12 and the CI dependencies from the README. The two Applications track main and need a published image. Start a dedicated profile with sufficient memory and free disk space. On an existing installation, check status first.

```bash
minikube start -p ai381-p2 --driver=docker --memory=5600 --cpus=5
k() { minikube -p ai381-p2 kubectl -- "$@"; }
k create namespace argocd --dry-run=client -o yaml | k apply -f -
k -n argocd apply --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml
k -n argocd rollout status deployment/argocd-repo-server --timeout=600s
k apply -f gitops/application.yaml -f gitops/assistant.yaml
bash scripts/demo.sh status
```

Wait for both Applications to become Synced and Healthy. Check the actual Git revision and container image IDs. A new GHCR tag alone does not restart pods. Set the same published SHA in both `deploy/registry/kustomization.yaml` and `deploy/assistant/kustomization.yaml` through a reviewed change for reproducible rollouts.

```bash
k -n argocd get applications -o custom-columns=NAME:.metadata.name,REVISION:.status.sync.revision
k -n churn get pods -o custom-columns=NAME:.metadata.name,IMAGE:.status.containerStatuses[0].imageID
bash scripts/demo.sh open
```

Keep these port forwards open. In a second shell with the Python environment active, warm up Ollama and check the deployed endpoints. The first request may be slow while weights load. Check memory and disk pressure if it times out. Reopen the tunnels after pod replacement.

```bash
bash scripts/demo.sh plan
bash scripts/demo.sh arabic
bash scripts/demo.sh risk
bash scripts/demo.sh risk-ar
bash scripts/demo.sh risk-low
bash scripts/demo.sh risk-low-ar
bash scripts/demo.sh risk-mid
bash scripts/demo.sh risk-mid-ar
bash scripts/demo.sh privacy
bash scripts/demo.sh injection
bash scripts/demo.sh eval
```

The individual requests call the deployed assistant on port 18001. The evaluation runs the local checkout against forwarded Ollama and churn endpoints. Expect 25 JOD for Fiber 100, 39 JOD for Fiber 500, and 80.21% risk for the reference customer. Verify both additional low-risk checks print 8.98% and no discount. Keep customer records synthetic.

For the middle case, the original customer has 30 months of service and total charges of 895.50. The classifier predicts Yes at 56.15%. This falls inside the range where the policy gives no offer instructions. Look for `offer: unspecified` in the response and a referral to support in both languages. The API label alone cannot determine discount eligibility.

### Diagnose a dependency outage

Only on the dedicated rehearsal profile, run `bash scripts/demo.sh fault`. This temporarily removes matching backends by adding a Service selector. Check the 502 trace for a failed `tool.predict_churn` span. The script restores the selector on exit. If interrupted, confirm the demo-fault label is absent from the selector and check ready endpoints. Run `bash scripts/demo.sh risk` again and verify a successful response with a new trace ID.

Use [Grafana](http://127.0.0.1:13000/d/telecom-agent) to correlate errors, p95 latency, concurrent work, traffic, tokens and the shift in short-tenure share. [Prometheus](http://127.0.0.1:19090/alerts) samples every five seconds. The 99% availability objective uses a rolling five-minute error ratio. Over 1% errors or a missing or unreachable scrape target for 30 seconds triggers the alert. A brief failure may clear before the hold time. Check the actual trace and graph even when no alert fires.
