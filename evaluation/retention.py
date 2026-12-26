"""Check the low-risk customer against the real churn API and Ollama in both languages."""

import json

from agent.runtime import Trace, answer
from evaluation.run import ROOT

LOW_RISK = json.loads((ROOT / "examples/low-risk.json").read_text())


def main():
    for lang, question, allowed in [
        ("en", "What is the churn risk and retention offer for this customer?",
         ["No discount applies.", "This customer does not qualify for a discount."]),
        ("ar", "ما احتمال مغادرة العميل وما هو عرض الاحتفاظ؟",
         ["لا يوجد خصم.", "لا يستحق العميل خصماً."]),
    ]:
        trace = Trace()
        response = answer(question, LOW_RISK, trace=trace)
        names = [s["name"] for s in trace.spans]
        text = response["answer"]
        if (
            response.get("prediction") != {"churn_prediction": "No", "churn_probability": 0.0898}
            or names != ["guardrails", "retrieval", "tool.predict_churn", "llm.chat"]
            or response.get("offer") != "no_discount"
            or "8.98%" not in text
            or text.split("%. ", 1)[-1] not in allowed
            or trace.spans[-1].get("policy_fallback")
        ):
            raise SystemExit(f"Low-risk policy regression ({lang}): {text}")
        print(f"Low risk ({lang}) PASS", text)


if __name__ == "__main__":
    main()
