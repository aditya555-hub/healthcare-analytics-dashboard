from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from live_store import read_table, refresh_live_data

app = FastAPI(title="Healthcare Analytics Dashboard API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "Healthcare Analytics API is running"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/live/refresh")
def live_refresh():
    """Fetch fresh data from the FHIR server and store it."""
    return refresh_live_data()


@app.get("/api/live/patients")
def live_patients():
    return read_table("live_patients")


@app.get("/api/live/conditions")
def live_conditions():
    return read_table("live_conditions")


from sqlalchemy import text as sql_text
import pandas as pd
from live_store import engine


@app.get("/api/admissions/summary")
def admissions_summary():
    """Number of admissions, average bill and stay per medical condition."""
    query = (
        "SELECT medical_condition, COUNT(*) AS cases, "
        "ROUND(AVG(billing_amount),2) AS avg_bill, "
        "ROUND(AVG(length_of_stay),1) AS avg_stay "
        "FROM admissions GROUP BY medical_condition ORDER BY cases DESC"
    )
    return pd.read_sql(query, engine).to_dict(orient="records")