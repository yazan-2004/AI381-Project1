# Group 17 · Telecom assistant field guide

## Explain it in a minute

A support agent can ask how much a plan costs or which retention offer applies to a customer. The assistant understands English and Arabic. For a plan question it looks up a passage from our small telecom knowledge base. When we also supply a customer record, it asks our Part 1 model for a churn probability. Ollama uses the facts and the score to explain the policy. A trace shows which steps ran and how long they took. We test the same behavior on GitHub before publishing an image and watch the live application in Grafana.

**Churn** means a customer leaves the company. The probability is a model estimate. **RAG** means retrieval-augmented generation. We find relevant facts before generating a reply. **GitOps** means Argo CD reads the deployment we committed to Git and brings Kubernetes into that state. A **pod** is the running Kubernetes unit containing a service's container.

Open the [architecture diagram](ARCHITECTURE.md) and follow the upper request path with the pointer. The lower path explains how a change reaches the cluster.

## Follow a request in the code

1. Open [the sample customer](examples/customer.json). There are 19 features, including tenure, contract and charges. The Part 1 [FastAPI service](app/main.py) loads a scikit-learn pipeline trained by [train_model.py](train_model.py). MLflow records training runs. The [promotion gate](promotion_gate.py) decides whether a candidate is eligible for release.
2. Open [the assistant endpoint](agent/server.py). `POST /ask` takes a question and an optional typed customer. Unknown customer fields and invalid categories return 422. Empty or oversized questions, recognized personal identifiers and prompt overrides are refused before retrieval or inference.
3. Open [policy.py](agent/policy.py) and [knowledge.json](agent/knowledge.json). The retriever normalizes text and digits, scores shared words and gives numbers extra weight so Fiber 100 and Fiber 500 are easier to distinguish. Each entry has English and Arabic versions. The data is fictional.
4. Open [runtime.py](agent/runtime.py). A structured customer explicitly requests the churn tool. The assistant calls `/predict` over HTTP and adds the returned probability to the policy context. The sample predicts Yes with probability 0.8021. That is 80.21%, above the 60% threshold for a 20% discount for three months. The application prints the exact score alongside the generated explanation.
5. Follow the trace ID to `/traces/{trace_id}`. A successful risk request has guardrails, retrieval, tool and LLM spans. A policy question skips the tool. A blocked request stops at guardrails. Dependency failures return 502 and a trace ID. The trace includes timings and failure types. Logs omit question text and customer fields.
6. Prometheus reads `/metrics` every five seconds. Grafana shows traffic, latency, error ratio, concurrent work, token rates, drift, availability and alert state. Drift here measures the absolute change in the fraction of customers with tenure up to 12 months. The reference is 2,186 of 7,043 dataset rows. The window holds at most 100 successful predictions. One example can cause a large jump.

## Run it on Minikube

**On the prepared Windows machine**, open PowerShell in the Part 2 repository and run `wsl -d AI381-Local-Rehearsal -u ai381 --cd "$PWD"`. In the Linux shell run `source ~/ai381-ci-venv/bin/activate` followed by `bash scripts/demo.sh status`. If the cluster is already healthy, go directly to the two-terminal demo below. Use the same environment in both terminals. After a reboot, start Docker in that distribution and run `minikube start -p ai381-p2` before checking status.

Use a Linux shell with Docker, Minikube, kubectl, Git and Python 3.12. From the repository root, install the dependencies once. Keep the shell environment active for the demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ci.txt
python -m pytest -q
```

For a fresh cluster, wait for a successful release on GitHub first. The two Applications expect the team's public repository and its GHCR image. The commands below install Argo CD on the dedicated Minikube profile. Allow time for the model and container downloads before the presentation.

```bash
minikube start -p ai381-p2 --driver=docker --memory=5600 --cpus=5
kubectl --context ai381-p2 create namespace argocd --dry-run=client -o yaml | kubectl --context ai381-p2 apply -f -
kubectl --context ai381-p2 -n argocd apply --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml
kubectl --context ai381-p2 -n argocd rollout status deployment/argocd-repo-server --timeout=600s
kubectl --context ai381-p2 apply -f gitops/application.yaml -f gitops/assistant.yaml
bash scripts/demo.sh status
```

Wait for both Applications to show Synced and Healthy. Check that Ollama is ready and the first test question works. Its model files persist in a volume. In a first terminal run `bash scripts/demo.sh open` and keep it running. Use a second terminal from the same directory and environment.

| Run | Point at |
|---|---|
| `bash scripts/demo.sh plan` | Fiber 100, price 25 JOD and source ID |
| `bash scripts/demo.sh arabic` | Arabic reply and the 39 JOD Fiber 500 price |
| `bash scripts/demo.sh risk` | Prediction, offer, tool span and model span |
| `bash scripts/demo.sh risk-ar` | Same structured prediction with an Arabic explanation |
| `bash scripts/demo.sh privacy` | PII refusal with one span |
| `bash scripts/demo.sh injection` | Arabic override refusal |
| `bash scripts/demo.sh eval` | Individual case results and the final gate verdict |

Open [assistant API](http://127.0.0.1:18001/docs), [Grafana](http://127.0.0.1:13000/d/telecom-agent) and [Prometheus alerts](http://127.0.0.1:19090/alerts). Generate several requests before showing the graphs. Rates require multiple samples. Use Ctrl+C in the first terminal to close the tunnels. If a pod is replaced during a rollout, reopen the tunnels.

## What a release must pass

The [workflow](.github/workflows/ci.yml) checks pull requests targeting main and pushes to main. Ruff, pytest and Bandit cover the source. The quality job starts a real Ollama server and the Part 1 API. [The golden set](evaluation/golden.jsonl) contains eight retrieval questions, two prediction turns and four refusals. The [scorer](evaluation/run.py) checks expected numbers, language cues, source, trace and tool output. At least 12 of 14 must pass the 85% floor. Both tool cases and all four refusals are mandatory. The scoring rule measures selected facts. A human should also review the wording of the answers.

A same-repo PR rehearses the churn deployment and pod recovery. A passing main run builds a shared image, smoke-tests both entry points, checks for fixable high and critical vulnerabilities and publishes to GHCR. The local model stays in its own Ollama volume. The two GitOps manifests track main. To deploy a specific build, set the same published commit tag in [the churn overlay](deploy/registry/kustomization.yaml) and [the assistant overlay](deploy/assistant/kustomization.yaml) in a reviewed change. Revert that change to roll back. The mutable main tag is for first setup.

## Four practical contributions

These assignments are a plan. Each person should make a real change, test it, open a PR from their own account and demonstrate that exact work. Use the individual GitHub history as evidence.

| Member | Work to own | What to show in the video |
|---|---|---|
| Aseel | Maintain the evaluation workflow and guardrail checks. Add a regression case, run it and explain how the gate blocks a release. | Show your PR, the workflow dependencies, a failing example and the corrected result. Explain why every safety case is mandatory. |
| Yazan | Extend prediction coverage with a second validated customer profile and a test comparing the direct API response with the assistant. | Show the customer fields, the actual POST to the churn service and the matching structured prediction. Explain why the model never has to invent missing fields. |
| Mohammad | Improve a dashboard panel or alert, run the cluster and verify a controlled outage and recovery. | Show your manifest change, Argo CD revision, the affected graph, failed span and recovered request. Explain how a Service routes traffic to pods. |
| Basel | Repeat the benchmark with a documented additional workload or repeated trials. Update the cost calculation and model recommendation with your measurements. | Show the command, raw results, one calculation and the Arabic quality comparison. Explain why minimizing tokens alone can lead to a poor answer. |

## Ten-minute live demo

| Time | Action |
|---|---|
| 0:00–1:00 | Show the diagram, state the user problem and open the running service. |
| 1:00–3:00 | Aseel opens a real PR with a small reviewed dashboard or configuration change. Show the workflow run, the bilingual results and the gate. Prepare the PR in advance so the checks can run before the live merge. |
| 3:00–4:15 | Mohammad shows the merged revision in Argo CD and the updated resource. A Git change to a Grafana panel updates the generated ConfigMap name, prompting a rollout. Reopen the tunnel if necessary. |
| 4:15–5:45 | Yazan runs the English or Arabic risk example. Follow the trace from retrieval through /predict to the LLM. |
| 5:45–7:30 | Mohammad runs the fault drill below. Point to the failed span, error ratio and successful recovery. |
| 7:30–8:30 | Basel opens [unit costs](COST.md) and [model comparison](MODEL_SELECTION.md). Explain the measured improvement and one limitation. |
| 8:30–10:00 | Everyone answers questions about their work. Keep the deployed app, Actions run and diagram open. |

**Fault drill.** Run `bash scripts/demo.sh risk` first. With the local demo tunnels active, run `bash scripts/demo.sh fault`. This temporarily changes the churn Service selector on the dedicated demo profile. With no matching backend the assistant reports 502. The trace should stop at `tool.predict_churn`. The script restores routing on exit. Argo CD may also self-heal it. Run `bash scripts/demo.sh risk` again to confirm recovery. The 99% availability objective uses a rolling five-minute window. An error share above 1% or an unavailable scrape target for 30 seconds triggers the alert. A brief error can remain in the window after the service recovers.

**What went wrong in rehearsal.** The starter tool used five features while our deployed model expects 19. We kept the original API and passed the validated record through the tool. In the local cluster, Grafana restarted during its SQLite setup under heavy disk load. Moving its temporary database to a bounded memory volume allowed the dashboard to load. The trade-off is that interactive edits disappear when a pod is replaced. Commit changes to the provisioned dashboard JSON.

## Each student's recording and submission

Record alone for six to eight minutes with your face, voice and running screen visible. Use real files and commands. Begin on your e-learning profile with your name and student ID visible and identify Group 17. Spend about three minutes showing your own contribution, GitHub history, running result and a design choice. Spend two minutes on the architecture and a request or change. Use the final two minutes for a decision, trade-off, actual failure and fix, and what you learned.

One member submits the public repository link on [e-learning](https://elearn.just.edu.jo/current/mod/assign/view.php?id=8204). Each member uploads their own StudentID_Project2.mp4 to the Part 2 individual video assignment on Teams, clicks Turn in and completes the separate self-check linked on e-learning. Check the final main revision and repository access before Tuesday 29 December 2026 at 11:59 PM.
