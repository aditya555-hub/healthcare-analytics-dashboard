import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from auth import init_users
from live_store import engine
from main import app

# No "with": this keeps the background FHIR task from starting during tests
client = TestClient(app)

SAMPLE = {
    "age": 63, "sex": 1, "cp": 4, "trestbps": 145, "chol": 233,
    "fbs": 1, "restecg": 2, "thalach": 150, "exang": 0,
    "oldpeak": 2.3, "slope": 3, "ca": 0, "thal": 6,
}


@pytest.fixture(scope="module", autouse=True)
def setup_users():
    init_users()


def auth(username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_data_requires_login():
    r = client.get("/api/analytics/overview")
    assert r.status_code == 401


def test_login_success():
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    assert r.json()["role"] == "admin"
    assert r.json()["access_token"]


def test_login_wrong_password():
    r = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_overview_returns_data():
    r = client.get("/api/analytics/overview", headers=auth("admin", "admin123"))
    assert r.status_code == 200
    data = r.json()
    assert data["kpis"]["total_admissions"] > 0
    assert len(data["by_condition"]) == 6


def test_filter_reduces_total():
    h = auth("admin", "admin123")
    total = client.get("/api/analytics/overview", headers=h).json()["kpis"]["total_admissions"]
    diabetes = client.get(
        "/api/analytics/overview", headers=h, params={"condition": "Diabetes"}
    ).json()["kpis"]["total_admissions"]
    assert 0 < diabetes < total


def test_sql_injection_is_harmless():
    r = client.get(
        "/api/analytics/overview",
        headers=auth("admin", "admin123"),
        params={"condition": "x' OR '1'='1"},
    )
    assert r.status_code == 200
    assert r.json()["kpis"]["total_admissions"] == 0


def test_doctor_cannot_export():
    r = client.get("/api/export/admissions.csv", headers=auth("doctor", "doctor123"))
    assert r.status_code == 403


def test_analyst_can_export_without_names():
    r = client.get("/api/export/admissions.csv", headers=auth("analyst", "analyst123"))
    assert r.status_code == 200
    header = r.text.splitlines()[0].split(",")
    assert "name" not in header
    assert "medical_condition" in header


def test_analyst_cannot_predict():
    r = client.post("/api/predict", json=SAMPLE, headers=auth("analyst", "analyst123"))
    assert r.status_code == 403


def test_doctor_predicts_risk():
    r = client.post("/api/predict", json=SAMPLE, headers=auth("doctor", "doctor123"))
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["risk_percent"] <= 100
    assert body["level"] in ("Low", "Moderate", "High")


def test_invalid_input_rejected():
    r = client.post(
        "/api/predict", json={**SAMPLE, "age": 500}, headers=auth("doctor", "doctor123")
    )
    assert r.status_code == 422


def test_no_duplicates_or_negative_values():
    df = pd.read_sql(text("SELECT * FROM admissions"), engine)
    assert df.drop(columns=["id"]).duplicated().sum() == 0
    assert (df["billing_amount"] >= 0).all()
    assert (df["length_of_stay"] >= 0).all()
    assert df.isnull().sum().sum() == 0