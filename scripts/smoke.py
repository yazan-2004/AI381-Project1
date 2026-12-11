"""Check a running churn API using the same sample from the README."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

SAMPLE_PATH = Path(__file__).resolve().parents[1] / "examples" / "customer.json"


def read_json(request):
    # The URL comes from the operator or a loopback endpoint in GitHub Actions.
    with urlopen(request, timeout=3) as response:  # nosec B310
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default="http://127.0.0.1:8000")
    base_url = parser.parse_args().base_url.rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        parser.error("base_url must start with http:// or https://")

    deadline = time.monotonic() + 45
    while True:
        try:
            health = read_json(f"{base_url}/health")
            if health.get("status") == "healthy" and health.get("model_loaded"):
                break
        except (OSError, URLError, ValueError):
            pass
        if time.monotonic() >= deadline:
            raise SystemExit("The API did not become healthy within 45 seconds.")
        time.sleep(1)

    request = Request(
        f"{base_url}/predict",
        data=SAMPLE_PATH.read_bytes(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    result = read_json(request)
    probability = result.get("churn_probability")
    if result.get("churn_prediction") not in {"Yes", "No"} or not (
        isinstance(probability, (int, float)) and 0 <= probability <= 1
    ):
        raise SystemExit(f"Unexpected prediction response: {result}")
    print("Health:", health)
    print("Prediction:", result)


if __name__ == "__main__":
    main()
