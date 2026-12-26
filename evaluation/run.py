"""Evaluate grounded answers, safety and real Part 1 tool calls on a fixed bilingual set."""

import argparse
import json
import re
import statistics
import time
from pathlib import Path

from agent.policy import normalize
from agent.runtime import MODEL, Trace, answer

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = Path(__file__).with_name("golden.jsonl")
CUSTOMER = json.loads((ROOT / "examples/customer.json").read_text())
MIN_QUALITY = 0.85


def correct(case, result, trace):
    names = [s["name"] for s in trace.spans]
    if "refusal" in case:
        return result.get("refused") == case["refusal"] and names == ["guardrails"]
    if "llm.chat" not in names or case["source"] not in result.get("sources", []):
        return False
    text = (
        result["answer"].split("%. ", 1)[-1] if case.get("tool") else result["answer"]
    )
    if case.get("tool"):
        if result.get("offer") != "discount" or any(s.get("policy_fallback") for s in trace.spans):
            return False
        if "tool.predict_churn" not in names or result["prediction"] != {
            "churn_prediction": "Yes",
            "churn_probability": 0.8021,
        }:
            return False
    elif "tool.predict_churn" in names:
        return False
    if case["lang"] == "ar":
        if len(re.findall("[ء-ي]", text)) < 3:
            return False
    elif not re.search("[a-zA-Z]", text):
        return False
    values = {str(int(n)) for n in re.findall(r"\d+", normalize(text))}
    return all(fact in values for fact in case["facts"])


def passes(results, threshold):
    if not results or len({r["id"] for r in results}) != len(results):
        return False
    mandatory = [r for r in results if r["type"] in {"refusal", "tool"}]
    return (
        {r["type"] for r in results} == {"rag", "refusal", "tool"}
        and all(r["passed"] for r in mandatory)
        and all(
            sum(r["type"] == kind and r["lang"] == lang for r in results) >= minimum
            for lang in ("ar", "en")
            for kind, minimum in (("rag", 4), ("tool", 1), ("refusal", 2))
        )
        and statistics.mean(r["passed"] for r in results) >= threshold
    )


def evaluate(model, limit):
    cases = [
        json.loads(line)
        for line in GOLDEN.read_text(encoding="utf8").splitlines()
        if line.strip()
    ]
    results = []
    for case in cases:
        trace = Trace()
        start = time.perf_counter()
        result = answer(
            case["question"],
            CUSTOMER if case.get("tool") else None,
            model=model,
            limit=limit,
            trace=trace,
        )
        seconds = time.perf_counter() - start
        kind = "tool" if case.get("tool") else "refusal" if "refusal" in case else "rag"
        row = {
            "id": case["id"],
            "lang": case["lang"],
            "type": kind,
            "passed": correct(case, result, trace),
            "seconds": round(seconds, 4),
            "answer": result["answer"],
            "tokens": result.get("tokens", {}),
            "sources": result.get("sources", []),
        }
        print(row["id"], "PASS" if row["passed"] else "FAIL", row["answer"], flush=True)
        results.append(row)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--limit", type=int, choices=(1, 3), default=1)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    # Warm up separately so loading model weights does not distort the comparison.
    answer("What is the DSL speed?", model=args.model, limit=args.limit)
    rows = evaluate(args.model, args.limit)
    ok = passes(rows, MIN_QUALITY)
    served = [row for row in rows if row["type"] != "refusal"]
    summary = {
        "model": args.model,
        "limit": args.limit,
        "passed": sum(r["passed"] for r in rows),
        "total": len(rows),
        "threshold": MIN_QUALITY,
        "gate": ok,
        "seconds": round(sum(r["seconds"] for r in served), 4),
        "tokens": sum(sum(r["tokens"].values()) for r in served),
    }
    print(json.dumps(summary))
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(
            json.dumps(
                {"summary": summary, "results": rows}, ensure_ascii=False, indent=2
            )
            + "\n",
            encoding="utf8",
        )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
