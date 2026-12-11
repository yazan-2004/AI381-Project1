# Architecture

The team trains a model offline, releases a container through GitHub Actions, and lets Argo CD reconcile the running deployment from Git.

```mermaid
flowchart LR
    D[Telco churn CSV] --> T[Training and holdout evaluation]
    T --> M[MLflow run and model registry]
    M --> G[Promotion gate]
    G --> A[Versioned model artifact]
    A --> B[Docker image build]
    P[Pull request] --> C[Ruff, pytest, Bandit]
    C --> R[Approved change on main]
    R --> B
    B --> S[Container smoke test and Trivy scan]
    S --> H[GHCR image tagged by commit]
    H --> K[Minikube Deployment]
    H --> F[Image tag in Git]
    F --> O[Argo CD reconcile]
    O --> K
    U[Client or smoke check] --> V[ClusterIP Service]
    V --> K
    K --> W[FastAPI and model]
    W --> U
```

**Training and inference.** The training pipeline builds preprocessing and classification together. The serving process loads the accepted joblib artifact bundled in the image. It needs no MLflow connection for prediction.

**Continuous integration and release.** Tests and a source scan run on pull requests and main. A passing main run builds one image, sends it a real sample request, scans it, and publishes that image using a commit SHA.

**GitOps and recovery.** Git is the source for the desired image and Kubernetes settings. Argo CD watches the registry overlay. A Git revert restores the previous reviewed image reference. A ClusterIP Service gives a stable endpoint while Kubernetes replaces pods. Port forwarding exposes it locally for the demo.
