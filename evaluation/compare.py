"""Run all candidates on one host. Quality gates apply to the release configuration."""

import json
import statistics

from agent.runtime import answer
from evaluation.run import MIN_QUALITY, evaluate, passes


def main():
    selected_passed = False
    for model, limit in [
        ("qwen2.5:3b", 3),
        ("qwen2.5:3b", 1),
        ("qwen3:4b-instruct", 1),
    ]:
        answer("What is the DSL speed?", model=model, limit=limit)
        rows = evaluate(model, limit)
        if model == "qwen2.5:3b" and limit == 1:
            selected_passed = passes(rows, MIN_QUALITY)
        served = [row for row in rows if row["type"] != "refusal"]
        arabic = [row for row in served if row["lang"] == "ar"]
        summary = {
            "model": model,
            "limit": limit,
            "passed": sum(row["passed"] for row in rows),
            "arabic_generated_passed": sum(row["passed"] for row in arabic),
            "generated": len(served),
            "seconds": round(sum(row["seconds"] for row in served), 4),
            "median_seconds": statistics.median(row["seconds"] for row in served),
            "input": sum(row["tokens"].get("input", 0) for row in served),
            "output": sum(row["tokens"].get("output", 0) for row in served),
        }
        print("MEASURED", json.dumps(summary))
        for row in rows:
            print("CASE_RESULT", json.dumps(row, ensure_ascii=False))
    return 0 if selected_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
