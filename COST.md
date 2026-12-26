# Part 2 · Cost per assistant answer

The measured units are tokens and elapsed seconds. Ollama runs locally, so the metered API fee per answer is zero. We estimate the electricity component separately. [Raw measurements](evaluation/measurements.json) · [GitHub Actions comparison](https://github.com/yazan-2004/AI381-Project1/actions/runs/51952401755/job/160627001258)

## Repeat measurement on the corrected release

The [hosted comparison at 21d73e1](https://github.com/yazan-2004/AI381-Project1/actions/runs/51975244607/job/160699020044) measured all three configurations on one CPU runner with the approved retention wording. Each run used a separate warm-up. All three passed the same 14 cases, including five generated Arabic answers. Cost per answer excludes the four input refusals. The two additional low-risk checks are separate from the benchmark.

| Model and passage limit | Input + output tokens | Seconds for ten answers | Mean seconds per answer | Estimated JOD per 1,000 |
|---|---:|---:|---:|---:|
| Qwen2.5 3B, up to three | 1,427 + 182 | 42.8092 | 4.2809 | 0.00428 |
| Qwen2.5 3B, one | 1,133 + 184 | 24.7009 | 2.4701 | 0.00247 |
| Qwen3 4B Instruct, one | 1,133 + 178 | 44.3789 | 4.4379 | 0.00444 |

Holding Qwen2.5 fixed, removing extra context saved 292 of 1,609 tokens (18.1%) and 18.1083 seconds (42.3%). The smaller prompt still supplied the expected source on this set. The energy estimate uses 30 W and 0.12 JOD per kWh. The local comparison below also favored one passage, but the time saving differed. Use paired measurements on the same host when estimating the effect.

## Local verification with constrained offers

We ran Qwen2.5 3B twice on the same laptop with Minikube-hosted Ollama and the churn API. Each run warmed up separately, then used the same 14 cases. The totals cover ten generated replies. Each gate passed 14/14. The two additional low-risk checks run separately. [Case-level local measurements](evaluation/retention_measurements.json)

| Passages | Tokens per answer | Total elapsed seconds | Mean seconds | Estimated JOD per 1,000 generated replies |
|---|---:|---:|---:|---:|
| Up to three | 160.7 | 40.9115 | 4.0912 | 0.00409 |
| One | 131.3 | 32.6945 | 3.2695 | 0.00327 |

One passage reduced usage from 1,607 to 1,313 tokens (18.3%) and elapsed time by 20.1% in this pair of trials. We applied the 30 W and 0.12 JOD/kWh assumptions below. Host load and run order can affect time. Compare within this pair only. With the runbook tunnels open, reproduce from Bash with the CI dependencies installed.

```bash
export CHURN_API_URL=http://127.0.0.1:18080 OLLAMA_URL=http://127.0.0.1:11435
python -m evaluation.run --limit 3
python -m evaluation.run --limit 1
```

## Original hosted comparison

The controlled comparison below is a historical measurement at [5e6a1e7](https://github.com/yazan-2004/AI381-Project1/commit/5e6a1e7). The later retention wording constraint changes two prompts. The additional low-risk CI checks are outside this benchmark. Run a fresh comparison before using these timings to budget a new release.

The baseline includes up to three matching passages. The release includes only the highest scoring passage. Each run evaluated the same ten generated answers and four blocked requests after a warm-up on one CPU runner. Time includes retrieval, the optional HTTP tool call and generation. Refusals are excluded from per-answer costs.

| Configuration | Input tokens | Output tokens | Total seconds | Tokens per answer | Seconds per answer | Cases passed |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 3B, up to three passages | 1,361 | 194 | 31.0930 | 155.5 | 3.1093 | 14/14 |
| Qwen2.5 3B, one passage | 1,067 | 195 | 19.3428 | 126.2 | 1.9343 | 14/14 |
| Qwen3 4B Instruct, one passage | 1,067 | 218 | 33.4655 | 128.5 | 3.3466 | 14/14 |

For Qwen2.5 the shorter context saved 294 input tokens and used one extra output token. Total usage fell from 1,555 to 1,262 tokens, a reduction of **18.8%**. Time fell by **37.8%** in this trial. Caching and host load can affect the time measurement. A single passage may omit useful details for compound questions.

## Translate the measurements into a budget

For an illustrative laptop budget, assume 30 W incremental draw and 0.12 JOD per kWh as in Part 1. Compute JOD per 1,000 generated answers as mean seconds × 1,000 × 0.030 kW ÷ 3,600 × 0.12. Power and tariff are assumptions. No electricity meter was attached to the runner.

| Scenario | kWh per 1,000 answers | JOD per 1,000 answers |
|---|---:|---:|
| Before | 0.02591 | 0.00311 |
| After | 0.01612 | 0.00193 |
| Alternative Qwen3 | 0.02789 | 0.00335 |

The estimate covers active inference only. Idle time, model downloads, storage, machine purchase, CI and cluster overhead are outside this calculation. Run `python -m evaluation.compare` with both models available to refresh the figures. [Model selection and method](MODEL_SELECTION.md)

# Part 1 · Service estimates

## Local project deployment

The required deployment runs on an existing laptop using Docker and Minikube. There is no cloud compute bill for that setup. For an electricity estimate, assume 30 W of additional power for 20 hours of development and demos. That is 0.60 kWh. At an illustrative 0.12 JOD/kWh, the incremental cost is about **0.07 JOD**. This excludes laptop purchase, the base electricity draw, and internet service.

GitHub currently lists GHCR container image storage and bandwidth as free. GitHub Actions costs depend on the repository's visibility and runner plan. The workflow uses standard Linux runners and runs for pull requests and main, so repeated builds should be counted against the account's applicable allowance if the repo becomes private. [GitHub Packages billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages) · [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## Optional Azure Container Apps estimate

Assume a Consumption app with a minimum of zero replicas, one active replica at 0.25 vCPU and 0.5 GiB, 40 aggregate active hours a month, and 100,000 requests. Use actual active replica time when replacing the estimate.

| Meter | Estimated monthly use | Published monthly free grant |
|---|---:|---:|
| CPU | 36,000 vCPU-seconds | 180,000 |
| RAM | 72,000 GiB-seconds | 360,000 |
| Incoming requests | 100,000 | 2,000,000 |

Estimated Container Apps usage charge is **$0/month** if the subscription has the full free grant available and actual use stays within this estimate. The free grant is shared at subscription level. Log ingestion, data transfer, additional storage, and other resources are separate and are excluded. The fee beyond the grant depends on the region and current rates. [Azure Container Apps pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/)

Set a budget alert and keep the minimum replica count at zero for a demo environment. An always-on replica trades lower cold-start latency for recurring compute use. The local artifacts and Minikube deployment do not require an Azure account.
