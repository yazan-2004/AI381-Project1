"""Promote a qualifying MLflow run and export the approved serving artifact."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import mlflow
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

EXPERIMENT = "Telco-Customer-Churn"
MODEL = "TelcoChurnModel"
ALIAS = "champion"
MIN_F1 = 0.60
MIN_ROC_AUC = 0.80
ARTIFACT = "candidate/churn_model.joblib"


def promote(client):
    experiment = client.get_experiment_by_name(EXPERIMENT)
    if experiment is None:
        raise SystemExit("Run train_model.py to create an experiment first.")

    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        order_by=["attributes.start_time DESC"],
        max_results=1,
    )
    if not runs or not runs[0].data.tags.get("candidate_model_uri"):
        raise SystemExit("No complete candidate. Run train_model.py first.")

    candidate = runs[0]
    metrics = candidate.data.metrics
    f1 = metrics["f1_score"]
    auc = metrics["roc_auc"]
    print(f"Candidate: F1={f1:.4f}, ROC AUC={auc:.4f}")
    if f1 < MIN_F1 or auc < MIN_ROC_AUC:
        raise SystemExit("Promotion rejected: candidate is below the metric floor.")

    try:
        champion = client.get_model_version_by_alias(MODEL, ALIAS)
    except MlflowException as error:
        if error.error_code == "RESOURCE_DOES_NOT_EXIST":
            champion = None
        else:
            raise

    if champion is not None:
        current = client.get_run(champion.run_id)
        if candidate.data.tags["dataset_sha256"] != current.data.tags.get("dataset_sha256"):
            raise SystemExit("Promotion rejected: candidate and champion used different datasets.")
        current_f1 = current.data.metrics["f1_score"]
        current_auc = current.data.metrics["roc_auc"]
        print(f"Champion: F1={current_f1:.4f}, ROC AUC={current_auc:.4f}")
        if f1 <= current_f1 or auc < current_auc:
            raise SystemExit("Promotion rejected: F1 must improve without a drop in ROC AUC.")

    version = mlflow.register_model(candidate.data.tags["candidate_model_uri"], MODEL)
    client.set_registered_model_alias(MODEL, ALIAS, version.version)
    print(f"Promoted model version {version.version} ({candidate.info.run_id}) to {ALIAS}.")


def export_champion(client, destination):
    champion = client.get_model_version_by_alias(MODEL, ALIAS)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        download_dir = Path(staging) / "download"
        download_dir.mkdir()
        downloaded = client.download_artifacts(champion.run_id, ARTIFACT, str(download_dir))
        staged_model = Path(staging) / destination.name
        shutil.copyfile(downloaded, staged_model)
        staged_model.replace(destination)
    print(f"Exported champion version {champion.version} to {destination}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-champion", type=Path, metavar="PATH")
    args = parser.parse_args()
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    client = MlflowClient()

    if args.export_champion:
        export_champion(client, args.export_champion)
    else:
        promote(client)


if __name__ == "__main__":
    main()
