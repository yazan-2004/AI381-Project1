# Architecture

## Part 2 · One assistant request and one release

```mermaid
flowchart TD
    Client["English or Arabic POST /ask"] --> Guard["Schema, length, PII and injection checks"]
    Guard -->|blocked| Refuse["Refusal or HTTP 422"]
    Guard -->|allowed| Agent["FastAPI assistant"]
    Agent --> Docs["Retrieve relevant telecom facts"]
    Docs -->|customer included| Tool["Part 1 POST /predict"]
    Tool --> ML["Trained churn pipeline"]
    ML -->|probability| Policy["Eligibility rules and approved replies"]
    Policy --> Context["Question and policy context"]
    Docs -->|general question| Context
    Context --> LLM["Ollama in Minikube"]
    LLM --> Output["Check offer wording and screen for personal data"]
    Output --> Answer["Answer, evidence IDs and trace ID"]
    Agent --> Trace["Trace spans for retrieval, tool and LLM"]
    Agent --> Metrics["Prometheus scrape every 5 seconds"]
    Metrics --> Dash["Grafana dashboard"]
    Metrics --> Alert["99% availability alert"]
    PR["Pull request"] --> CI["Tests, scans and real bilingual evaluation"]
    CI -->|passing main run| Publish["GHCR image"]
    Bench["Compare two models and passage limits"] --> Report["Measured tokens, time and estimated unit cost"]
    Git["Git deployment manifests"] --> Argo["Argo CD"]
    Argo --> Cluster["Minikube workloads"]
    Publish --> Cluster
```

The customer record goes to the Part 1 API. The language model receives the probability and permitted wording alongside the question and policy. Above 60% the offer is 20% off for three months. Below 30% there is no discount. The policy is silent from 30% through 60% inclusive, so the response refers the customer to support. Unapproved wording falls back to a safe phrase and sets `policy_fallback` on the LLM span. CI rejects a fallback on evaluated customer turns. The caller gets the structured prediction and offer code. Timing spans omit the submitted question and customer fields. The agent keeps the latest 100 traces in memory and emits JSON to its logs.

The two Argo CD Applications share the `churn` namespace. The API and assistant use the same image with separate entry points. An image push alone does not change the Kubernetes pod template. Pin a published SHA in both image overlays for a repeatable release.

## Part 1 · Training and delivery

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
