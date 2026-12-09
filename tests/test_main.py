
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def valid_customer():
    return {
        "gender": "Male",
        "SeniorCitizen": 0,
        "Partner": "Yes",
        "Dependents": "No",
        "tenure": 12,
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "Yes",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "Yes",
        "StreamingMovies": "No",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 75.5,
        "TotalCharges": 906.0
    }


# Home endpoint tests

def test_home():
    response = client.get("/")
    assert response.status_code == 200


def test_home_message():
    response = client.get("/")
    assert "message" in response.json()


# Health endpoint tests

def test_health():
    response = client.get("/health")
    assert response.status_code == 200


def test_health_status():
    response = client.get("/health")
    assert response.json()["status"] == "healthy"


def test_health_model_loaded():
    response = client.get("/health")
    assert response.json()["model_loaded"] is True


# Prediction endpoint tests

def test_predict_valid_customer():
    response = client.post("/predict", json=valid_customer())
    assert response.status_code == 200


def test_predict_returns_prediction():
    response = client.post("/predict", json=valid_customer())
    assert response.json()["churn_prediction"] in ["Yes", "No"]


def test_predict_returns_probability():
    response = client.post("/predict", json=valid_customer())
    assert "churn_probability" in response.json()


def test_predict_probability_range():
    response = client.post("/predict", json=valid_customer())

    probability = response.json()["churn_probability"]

    assert 0 <= probability <= 1


def test_predict_invalid_senior_citizen():
    data = valid_customer()
    data["SeniorCitizen"] = 5

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_negative_tenure():
    data = valid_customer()
    data["tenure"] = -1

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_missing_field():
    data = valid_customer()
    del data["gender"]

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_negative_monthly_charges():
    data = valid_customer()
    data["MonthlyCharges"] = -10

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_tenure_over_100():
    data = valid_customer()
    data["tenure"] = 120

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_negative_senior_citizen():
    data = valid_customer()
    data["SeniorCitizen"] = -1

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_negative_total_charges():
    data = valid_customer()
    data["TotalCharges"] = -50

    response = client.post("/predict", json=data)

    assert response.status_code == 422


def test_predict_empty_request():
    response = client.post("/predict", json={})

    assert response.status_code == 422


def test_predict_invalid_monthly_charges():
    data = valid_customer()
    data["MonthlyCharges"] = -1

    response = client.post("/predict", json=data)

    assert response.status_code == 422
