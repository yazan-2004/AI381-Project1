"""Compare both HTTP handlers with the bundled classifier and a controlled wording choice."""

import json

import pytest
from fastapi.testclient import TestClient

from agent import runtime, server
from app.main import app
from evaluation.retention import LOW_RISK
from evaluation.run import CUSTOMER


@pytest.mark.parametrize("question", ["What offer applies?", "ما هو عرض الاحتفاظ؟"])
@pytest.mark.parametrize(
    "profile,score,decision",
    [
        (LOW_RISK, 0.0898, "no_discount"),
        (dict(CUSTOMER, tenure=30, TotalCharges=895.5), 0.5615, "unspecified"),
        (CUSTOMER, 0.8021, "discount"),
    ],
)
def test_assistant_preserves_classifier_output(monkeypatch, question, profile, score, decision):
    classifier = TestClient(app)
    assistant = TestClient(server.app)
    direct = classifier.post("/predict", json=profile)
    assert direct.status_code == 200
    assert direct.json()["churn_probability"] == score

    def post(url, json, timeout):
        assert url == f"{runtime.CHURN}/predict"
        assert json == profile
        return classifier.post("/predict", json=json)

    monkeypatch.setattr(runtime.httpx, "post", post)
    monkeypatch.setattr(runtime, "generate", lambda prompt, model, options: (json.dumps(options[0]), {}))
    response = assistant.post("/ask", json={"question": question, "customer": profile})
    assert response.status_code == 200
    turn = response.json()
    assert turn["prediction"] == direct.json()
    assert turn["offer"] == decision
    assert f"{score:.2%}" in turn["answer"]
    assert ("20%" in turn["answer"]) == (decision == "discount")
    if decision == "unspecified":
        assert "support" in turn["answer"] or "الدعم" in turn["answer"]
    spans = assistant.get("/traces/" + turn["trace_id"]).json()["spans"]
    assert [s["name"] for s in spans] == ["guardrails", "retrieval", "tool.predict_churn", "llm.chat"]
    assert not spans[-1]["policy_fallback"]
