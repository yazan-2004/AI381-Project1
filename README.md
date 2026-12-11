# Telco Customer Churn Prediction API

## 1. Project Description

A Machine Learning API that predicts whether a telecommunications customer is likely to leave the company (Churn).

The project uses the IBM Telco Customer Churn dataset and provides a REST API built with FastAPI. A trained Machine Learning model performs predictions and returns the churn probability for each customer.

## 2. Technologies

- Python 3.12
- FastAPI
- Scikit-learn
- Pandas
- Joblib
- Pytest
- Bandit
- Docker

## 3. Project Structure

```text
AI381-Project1/
├── app/
│   ├── __init__.py
│   └── main.py
├── tests/
│   └── test_main.py
├── models/
│   └── churn_model.joblib
├── Telco-Customer-Churn.csv
├── train_model.py
├── Dockerfile
├── requirements.txt
└── README.md
```

## 4. Dataset

IBM Telco Customer Churn dataset.

- Total records: 7,043
- Total columns: 21
- Target column: Churn
- Customers who stayed: 5,174
- Customers who churned: 1,869

The `customerID` column is excluded from model training.

Empty values in `TotalCharges` are converted to missing numeric values and handled by the preprocessing pipeline.

## 5. Model Training

The project uses Logistic Regression for binary classification.

The training pipeline includes:

- Numerical data preprocessing using median imputation and StandardScaler.
- Categorical data preprocessing using most-frequent imputation and OneHotEncoder.
- Train-test split (80% training, 20% testing).
- Class balancing using `class_weight="balanced"`.

To train the model:

```bash
.venv/Scripts/python.exe train_model.py
```

The trained model and preprocessing pipeline are saved together:

```text
models/churn_model.joblib
```
## 6. Model Evaluation

Initial evaluation results:

| Metric | Score |
|---|---:|
| Accuracy | 73.81% |
| Precision | 50.43% |
| Recall | 78.34% |
| F1 Score | 61.36% |
| ROC AUC | 84.13% |

These results are based on the initial 80/20 train-test split.

## 7. Installation

Create a virtual environment:

```bash
python -m venv .venv
```

Install dependencies:

```bash
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

## 8. Run the API

Start the FastAPI application:

```bash
.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

## 9. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | API welcome message |
| GET | /health | API and model health check |
| POST | /predict | Predict customer churn |

### Prediction Response Example

```json
{
  "churn_prediction": "Yes",
  "churn_probability": 0.857
}
```

The prediction is either `Yes` or `No`, and the probability represents the model's estimated probability of churn.

## 10. Run Tests

Run the automated tests:

```bash
.venv/Scripts/python.exe -m pytest -v
```

Current result: **18 tests passed.**

The tests cover API endpoints, input validation, model loading, prediction output, and probability range.

## 11. Security Scan

Run Bandit:

```bash
.venv/Scripts/python.exe -m bandit -r app
```

Latest result: **No issues identified.**

## 12. Docker

Build the Docker image:

```bash
docker build -t ai381-churn-api:latest .
```

Run the container:

```bash
docker run -d --name ai381-churn-container -p 8001:8000 ai381-churn-api:latest
```

Open the Docker API documentation:

http://localhost:8001/docs

The Docker image includes the FastAPI application and the trained model.

## 13. Current Status

- FastAPI backend implemented.
- Machine Learning model trained and evaluated.
- Preprocessing pipeline integrated with the model.
- Model integrated with the prediction endpoint.
- 18 automated tests passing.
- Bandit security scan completed successfully.
- Docker image built and tested.
- Prediction endpoint verified inside Docker.

## 14. Future Improvements

- Compare additional Machine Learning algorithms.
- Improve model performance.
- Integrate MLflow experiment tracking and model promotion.
- Add CI/CD automation.
- Deploy the service to Minikube using Kubernetes manifests.