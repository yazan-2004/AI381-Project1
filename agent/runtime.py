"""One agent turn. A supplied, validated customer explicitly requests the churn tool."""

import os
import time
from contextlib import contextmanager
from uuid import uuid4

import httpx

from agent.policy import blocked, language, retrieve

MODEL = os.getenv("LLM_MODEL", "qwen2.5:3b")
OLLAMA = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
CHURN = os.getenv("CHURN_API_URL", "http://127.0.0.1:8000")
SYSTEM = (
    "Answer the question from the supplied telecom facts only. "
    "Use one short sentence in the requested language. Keep numbers exact. "
    "If facts are missing, say you don't know. Do not give personal data."
)


class Trace:
    def __init__(self):
        self.started = time.perf_counter()
        self.id = uuid4().hex
        self.spans = []

    @contextmanager
    def span(self, name, **attributes):
        start = time.perf_counter()
        record = {
            "name": name,
            "start_ms": round((start - self.started) * 1000, 2),
            "status": "ok",
            **attributes,
        }
        self.spans.append(record)
        try:
            yield record
        except Exception as error:
            record.update(status="error", error=type(error).__name__)
            raise
        finally:
            record["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)


def predict_churn(customer):
    response = httpx.post(f"{CHURN}/predict", json=customer, timeout=8)
    response.raise_for_status()
    data = response.json()
    if (
        data["churn_prediction"] not in {"Yes", "No"}
        or not 0 <= data["churn_probability"] <= 1
    ):
        raise ValueError("Invalid churn response")
    return {key: data[key] for key in ("churn_prediction", "churn_probability")}


def generate(prompt, model):
    response = httpx.post(
        f"{OLLAMA}/api/chat",
        json={
            "model": model,
            "stream": False,
            "think": False,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
            "options": {
                "temperature": 0,
                "seed": 17,
                "num_predict": 80,
                "num_ctx": 2048,
            },
        },
        timeout=120,
    )
    response.raise_for_status()
    data = response.json()
    text = data["message"]["content"].strip()
    if not text:
        raise ValueError("Empty response")
    return text, {"input": data["prompt_eval_count"], "output": data["eval_count"]}


def answer(question, customer=None, *, trace=None, model=MODEL, limit=1):
    trace = trace or Trace()
    lang = language(question)
    with trace.span("guardrails", language=lang) as span:
        reason = blocked(question)
        span["reason"] = reason
        if reason:
            return {
                "refused": reason,
                "answer": "طلب مرفوض" if lang == "ar" else "Request refused.",
            }
    with trace.span("retrieval") as span:
        docs = (
            retrieve("retention" if lang == "en" else "الاحتفاظ", lang, limit)
            if customer
            else retrieve(question, lang, limit)
        )
        sources = [doc["id"] for doc in docs]
        span["sources"] = sources
        facts = "\n".join(doc[lang] for doc in docs)
    prediction = None
    if customer:
        with trace.span("tool.predict_churn", endpoint="/predict"):
            prediction = predict_churn(customer)
        risk = prediction["churn_probability"] * 100
        facts += (
            f"\nCustomer churn probability = {risk:.2f}%. Explain the applicable offer."
        )
    target = "Arabic" if lang == "ar" else "English"
    prompt = f"Facts:\n{facts}\nQuestion: {question}\nAnswer in {target}:"
    with trace.span("llm.chat", model=model) as span:
        text, tokens = generate(prompt, model)
        span["tokens"] = tokens
    if blocked(text) == "pii":
        return {
            "refused": "output_pii",
            "answer": "طلب مرفوض" if lang == "ar" else "Request refused.",
        }
    if prediction:
        label = "احتمال المغادرة" if lang == "ar" else "Churn probability"
        text = f"{label}: {risk:.2f}%. {text}"
    return {
        "answer": text,
        "sources": sources,
        "prediction": prediction,
        "tokens": tokens,
    }
