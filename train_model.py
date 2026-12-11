
import pandas as pd
import joblib
import mlflow
import mlflow.sklearn

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report,
    confusion_matrix,
)


# MLflow configuration
mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("Telco-Customer-Churn")


# 1. Load dataset
DATA_PATH = Path("Telco-Customer-Churn.csv")
DATASET_HASH = sha256(DATA_PATH.read_bytes()).hexdigest()

df = pd.read_csv(DATA_PATH)

# 2. Clean TotalCharges
df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"].str.strip().replace("", pd.NA),
    errors="coerce"
)

# 3. Separate features and target
X = df.drop(columns=["customerID", "Churn"])
y = df["Churn"].map({"No": 0, "Yes": 1})

# 4. Identify column types
numeric_features = X.select_dtypes(
    include=["int64", "float64"]
).columns.tolist()

categorical_features = X.select_dtypes(
    include=["object", "str"]
).columns.tolist()

# 5. Preprocess numerical columns
numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
])

# 6. Preprocess categorical columns
categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore")),
])

# 7. Combine preprocessing
preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, numeric_features),
    ("categorical", categorical_pipeline, categorical_features),
])

# 8. Build complete ML pipeline
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42,
    )),
])

# 9. Split data
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y,
)

# 10. Train and track with MLflow
with mlflow.start_run(run_name="Logistic-Regression"):
    mlflow.set_tag("dataset_sha256", DATASET_HASH)

    mlflow.log_params({
        "model_type": "LogisticRegression",
        "max_iter": 1000,
        "class_weight": "balanced",
        "random_state": 42,
        "test_size": 0.2,
    })

    print("Training model...")
    model.fit(X_train, y_train)

    # 11. Evaluate model
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, predictions)
    precision = precision_score(y_test, predictions)
    recall = recall_score(y_test, predictions)
    f1 = f1_score(y_test, predictions)
    roc_auc = roc_auc_score(y_test, probabilities)

    print("\nModel Evaluation")
    print("----------------")
    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"ROC AUC:   {roc_auc:.4f}")

    print("\nClassification Report:")
    print(classification_report(
        y_test,
        predictions,
        target_names=["No Churn", "Churn"],
    ))

    print("Confusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    # 12. Log evaluation metrics
    mlflow.log_metrics({
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "roc_auc": roc_auc,
    })

    # Save the candidate with this run. The serving artifact changes only after promotion.
    with TemporaryDirectory() as staging:
        candidate_path = Path(staging) / "churn_model.joblib"
        joblib.dump(model, candidate_path)
        mlflow.log_artifact(str(candidate_path), artifact_path="candidate")

    model_info = mlflow.sklearn.log_model(
        sk_model=model,
        name="churn_model",
        skops_trusted_types=["numpy.dtype"],
    )
    mlflow.set_tag("candidate_model_uri", model_info.model_uri)
    print(f"MLflow candidate run: {mlflow.active_run().info.run_id}")
