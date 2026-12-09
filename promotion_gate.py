
import mlflow
from mlflow.tracking import MlflowClient

# MLflow configuration
mlflow.set_tracking_uri("sqlite:///mlflow.db")

client = MlflowClient()

EXPERIMENT_NAME = "Telco-Customer-Churn"
MODEL_NAME = "TelcoChurnModel"

MIN_F1_SCORE = 0.60
MIN_ROC_AUC = 0.80

# Find experiment
experiment = client.get_experiment_by_name(EXPERIMENT_NAME)

if experiment is None:
    raise Exception("Experiment not found!")

# Get latest successful run
runs = client.search_runs(
    experiment_ids=[experiment.experiment_id],
    filter_string="attributes.status = 'FINISHED'",
    order_by=["attributes.start_time DESC"],
    max_results=1,
)

if not runs:
    raise Exception("No successful training runs found!")

run = runs[0]

f1_score = run.data.metrics.get("f1_score", 0)
roc_auc = run.data.metrics.get("roc_auc", 0)

print("Model Evaluation")
print("----------------")
print(f"F1 Score: {f1_score:.4f}")
print(f"ROC AUC: {roc_auc:.4f}")

# Promotion decision
if f1_score >= MIN_F1_SCORE and roc_auc >= MIN_ROC_AUC:

    print("\nPROMOTION APPROVED")

    # Register model
    model_uri = f"runs:/{run.info.run_id}/churn_model"

    registered_model = mlflow.register_model(
        model_uri=model_uri,
        name=MODEL_NAME,
    )

    print("\nModel registered successfully!")
    print(f"Model Name: {registered_model.name}")
    print(f"Model Version: {registered_model.version}")

else:
    print("\nPROMOTION REJECTED")
    print("Model did not meet the required thresholds.")
