# Cost estimate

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
