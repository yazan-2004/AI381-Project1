#!/usr/bin/env bash
# Run from the repository root. This targets only a local Minikube profile.
set -euo pipefail
profile=${PROFILE:-ai381-p2}
k() { minikube -p "$profile" kubectl -- "$@"; }
churn() { k -n churn "$@"; }
port=${AGENT_PORT:-18001}
ask() { python3 scripts/ask.py "$1" --url "http://127.0.0.1:$port"; }

case "${1:-status}" in
  status)
    k -n argocd get applications
    churn get deployments,pods,svc
    ;;
  open)
    children=()
    cleanup() {
      for pid in "${children[@]}"; do kill "$pid" 2>/dev/null || true; done
    }
    trap cleanup EXIT
    trap 'exit 0' INT TERM
    for mapping in "assistant $port:80" "assistant-prometheus 19090:9090" \
                   "assistant-grafana 13000:3000" "churn-api 18080:80" "ollama 11435:11434"; do
      read -r service ports <<< "$mapping"
      churn port-forward "svc/$service" "$ports" &
      children+=("$!")
    done
    echo "Grafana http://127.0.0.1:13000/d/telecom-agent"
    echo "Prometheus http://127.0.0.1:19090/alerts"
    echo "Agent http://127.0.0.1:$port/docs"
    wait -n
    ;;
  plan|arabic|risk|risk-ar|risk-low|risk-low-ar|risk-mid|risk-mid-ar|privacy|injection)
    ask "$1"
    ;;
  fault)
    # Temporarily remove the demo Service's backend without touching its pods.
    # The exit trap and Argo CD self-heal both restore routing.
    if [[ "$profile" != "ai381-p2" ]]; then
      echo "The fault drill is limited to the ai381-p2 Minikube profile." >&2
      exit 1
    fi
    original=$(churn get svc churn-api -o jsonpath='{.spec.selector.demo-fault}')
    [[ -z "$original" ]] || { echo "Existing drill label found"; exit 1; }
    restore() {
      churn patch svc churn-api --type merge -p '{"spec":{"selector":{"demo-fault":null}}}'
    }
    trap restore EXIT
    churn patch svc churn-api --type merge -p '{"spec":{"selector":{"demo-fault":"offline"}}}'
    sleep 1
    result=$(ask risk) || true
    echo "$result"
    if ! grep -q 'tool.predict_churn error' <<< "$result"; then
      echo "The trace did not confirm a tool failure. Check the service and tunnel."
      exit 1
    fi
    restore
    trap - EXIT
    echo "Routing restored. Check the trace above, then run the risk case again."
    ;;
  eval)
    CHURN_API_URL=http://127.0.0.1:18080 OLLAMA_URL=http://127.0.0.1:11435 python3 -m evaluation.run
    CHURN_API_URL=http://127.0.0.1:18080 OLLAMA_URL=http://127.0.0.1:11435 python3 -m evaluation.retention
    ;;
  *)
    echo "Choose status, open, plan, arabic, risk, risk-ar, risk-low, risk-low-ar, risk-mid, risk-mid-ar, privacy, injection, fault or eval." >&2
    exit 2
    ;;
esac
