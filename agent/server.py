"""Single-worker agent API with bounded, metadata-only traces and Prometheus metrics."""

import json
import time
from collections import OrderedDict, deque
from threading import Lock
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel, ConfigDict, Field

from agent.runtime import Trace, answer

app = FastAPI(title="Telecom assistant")
requests = Counter("agent_requests", "Completed agent turns", ["outcome"])
duration = Histogram(
    "agent_duration_seconds",
    "Agent turn duration",
    buckets=(0.1, 0.5, 1, 2, 5, 10, 20, 40, 90, 120),
)
tokens = Counter("agent_tokens", "Ollama token count", ["kind"])
active = Gauge("agent_in_flight", "Concurrent turns")
drift = Gauge(
    "agent_tenure_drift", "Absolute shift of short-tenure share vs training data"
)
traces = OrderedDict()
recent = deque(maxlen=100)
# Fraction of rows with tenure <= 12 in the versioned Telco CSV.
BASELINE_SHARE = 2186 / 7043
lock = Lock()
for outcome in ("ok", "refused", "error"):
    requests.labels(outcome)
for kind in ("input", "output"):
    tokens.labels(kind)

YesNo = Literal["Yes", "No"]
InternetAddon = Literal["Yes", "No", "No internet service"]


class Customer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    gender: Literal["Female", "Male"]
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: YesNo
    Dependents: YesNo
    tenure: int = Field(ge=0, le=100)
    PhoneService: YesNo
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: InternetAddon
    OnlineBackup: InternetAddon
    DeviceProtection: InternetAddon
    TechSupport: InternetAddon
    StreamingTV: InternetAddon
    StreamingMovies: InternetAddon
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: YesNo
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ]
    MonthlyCharges: float = Field(ge=0, le=10000)
    TotalCharges: float = Field(ge=0, le=1000000)


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str
    customer: Customer | None = None


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(
        status_code=422, content={"error": "Invalid question or customer fields"}
    )


@app.get("/health")
def health():
    return {"status": "alive"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.get("/traces/{trace_id}")
def get_trace(trace_id: str):
    with lock:
        if trace_id not in traces:
            raise HTTPException(404, "Trace expired or unknown")
        return traces[trace_id]


@app.post("/ask")
def ask(turn: Turn):
    trace = Trace()
    outcome = "error"
    active.inc()
    try:
        customer = turn.customer.model_dump() if turn.customer else None
        result = answer(turn.question, customer, trace=trace)
        outcome = "refused" if result.get("refused") else "ok"
        for kind, count in result.get("tokens", {}).items():
            tokens.labels(kind).inc(count)
        if customer and result.get("prediction"):
            with lock:
                recent.append(customer["tenure"] <= 12)
                drift.set(abs(sum(recent) / len(recent) - BASELINE_SHARE))
        return {"trace_id": trace.id, **result}
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        return JSONResponse(
            status_code=502,
            content={"error": "Dependency failed", "trace_id": trace.id},
        )
    finally:
        elapsed = time.perf_counter() - trace.started
        requests.labels(outcome).inc()
        duration.observe(elapsed)
        active.dec()
        record = {
            "trace_id": trace.id,
            "outcome": outcome,
            "elapsed_ms": round(elapsed * 1000, 2),
            "spans": trace.spans,
        }
        with lock:
            traces[trace.id] = record
            if len(traces) > 100:
                traces.popitem(last=False)
        print(json.dumps(record), flush=True)
