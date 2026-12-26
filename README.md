# Telecom assistant and churn prediction API

## Part 2 · Try the assistant

The bilingual assistant answers English and Arabic questions about fictional Wadi Telecom plans. A request with a structured customer record uses the original churn service. Code applies the retention policy to the returned probability and Ollama chooses an approved explanation. The example plan and retention facts are adapted from the AI381 Lab 6 starter.

The Minikube Docker runtime has no NVIDIA runtime. We use the Lab 6 `choose_model.py --cpu` choice, Qwen2.5 3B through Ollama. It runs within the pod's 3,600 MiB memory limit, serves the same chat API in CI and on the laptop, and needs no external inference service. [Deployment and verification steps](RUNBOOK.md#part-2-assistant-on-minikube) include both Argo CD Applications.

Install Python 3.12 dependencies with `python -m pip install -r requirements-ci.txt`. Start Docker and run these commands from the repo root. The first model download is about 2 GB.

```bash
docker compose --profile assistant up -d --build
docker compose exec ollama ollama pull qwen2.5:3b
python scripts/smoke.py
python scripts/ask.py arabic
python scripts/ask.py risk
python scripts/ask.py privacy
python -m evaluation.run
python -m evaluation.retention
```

The API reference is at [localhost:8001/docs](http://127.0.0.1:8001/docs). Each turn includes a trace ID. Read it through `GET /traces/{trace_id}`. Stop the local profile with `docker compose --profile assistant down`. The named volume keeps the model for the next run.

The original 14-case gate requires at least 85% plus all refusals and tool calls. The second command checks two additional low-risk turns against the live services. Both commands must succeed before CI can publish. See the [architecture](ARCHITECTURE.md), [model comparison](MODEL_SELECTION.md) and [unit costs](COST.md).

## Part 1 · Prediction API

AI381 Part 1 turns a trained churn model into a service a team can test, package, release, and operate. A JSON request to FastAPI returns `Yes` or `No` and a probability from 0 to 1. It is a demonstration based on the IBM Telco Customer Churn dataset.

## Start the service

With Docker Desktop running, use this from the repository root:

```bash
docker compose up --build
```

Open the interactive API at [localhost:8000/docs](http://localhost:8000/docs). In a second terminal:

```bash
python scripts/smoke.py
```

The smoke check waits for `GET /health` and submits [the sample input](examples/customer.json) to `POST /predict`. Use `docker compose down` to stop the local stack.

## How the system fits together

See the [architecture diagram](ARCHITECTURE.md), the [deployment and rollback runbook](RUNBOOK.md), and the [cost estimates](COST.md).

| Component | What it does |
|---|---|
| `train_model.py` | Cleans the data, fits preprocessing and logistic regression in one pipeline, evaluates on a stratified 20% holdout, and logs the run in MLflow. |
| `promotion_gate.py` | Evaluates a trained candidate before marking it as the release model in the registry. |
| `app/main.py` | Loads the serialized scikit-learn pipeline and validates prediction requests with Pydantic. |
| `.github/workflows/ci.yml` | Runs Ruff, pytest and Bandit on pull requests and `main`; on `main` it also builds, smoke-tests, and scans the image before publishing it to GHCR. |
| `deploy/`, `gitops/application.yaml` | Define the Minikube workload and tell Argo CD where to find the Git-managed release. |

## Development checks

Use Python 3.12. The API dependencies pin scikit-learn to the version recorded in the checked-in model. Install [the CI requirements](requirements-ci.txt) for linting, tests and the source scan. Install [the full requirements](requirements.txt) for MLflow training.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ci.txt
python -m ruff check app tests scripts train_model.py promotion_gate.py
python -m pytest -q
python -m bandit -r app scripts train_model.py promotion_gate.py
```

The dataset has 7,043 rows. The baseline excludes customer ID, imputes missing values, standardizes numeric inputs, and one-hot encodes categorical inputs. The saved pipeline bundles preprocessing with the classifier, so the API applies the same transformations when serving predictions. The baseline measured 0.6136 F1 and 0.8413 ROC AUC on the 20% holdout. These scores describe the dataset split, not expected accuracy on a new telecom population.

## Train and promote a candidate

Install the full dependencies with `python -m pip install -r requirements.txt`. Run these commands from the repository root:

```bash
python train_model.py
python promotion_gate.py
python promotion_gate.py --export-champion models/churn_model.joblib
```

Training logs a candidate to the local MLflow store. The first champion has to meet the metric floors. Later candidates must improve F1 without reducing ROC AUC on the same dataset and fixed holdout. A rejection exits with an error and preserves the current champion. Exporting is deliberate. Review the updated artifact in Git before the release workflow packages it. If the local MLflow database predates this candidate format, run training again to create a compatible run.

## Release and deploy

After a successful run on `main`, GitHub Actions publishes `ghcr.io/yazan-2004/ai381-project1:<full-commit-sha>`. Use the commit tag shown in the Actions summary. The `main` image tag exists for the first bootstrap. To make a release reproducible, commit the published SHA in [the registry overlay](deploy/registry/kustomization.yaml). Argo CD syncs that Git change and Kubernetes rolls out the new image. The PR workflow also rehearses Argo CD sync and pod replacement on a disposable Minikube cluster using the local image overlay. See the runbook for registry access, local verification and rollback.
