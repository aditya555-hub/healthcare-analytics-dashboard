from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from fhir_client import fetch_conditions, fetch_patients

DB_PATH = Path(__file__).parent / "healthcare.db"
engine = create_engine(f"sqlite:///{DB_PATH}")

# Remembers when the last refresh happened and whether it failed
STATE = {"last_refresh": None, "last_error": None}


def refresh_live_data(count=50):
    """Pull fresh data from the FHIR API and store it locally."""
    patients = pd.DataFrame(fetch_patients(count))
    conditions = pd.DataFrame(fetch_conditions(count))

    patients.to_sql("live_patients", engine, if_exists="replace", index=False)
    conditions.to_sql("live_conditions", engine, if_exists="replace", index=False)

    return {"patients_saved": len(patients), "conditions_saved": len(conditions)}


def safe_refresh(count=50):
    """Refresh, but never crash if the public server is slow or down."""
    try:
        result = refresh_live_data(count)
        STATE["last_refresh"] = datetime.now(timezone.utc).isoformat()
        STATE["last_error"] = None
        return result
    except Exception as e:
        STATE["last_error"] = str(e)[:200]
        return None


def read_table(table_name):
    """Read a table and return it as a list of dictionaries."""
    try:
        df = pd.read_sql(f"SELECT * FROM {table_name}", engine)
    except Exception:
        return []
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict(orient="records")


def _counts(series):
    return [{"name": str(k), "value": int(v)} for k, v in series.items()]


def live_overview():
    """Summary of the live data for the dashboard."""
    patients = pd.DataFrame(read_table("live_patients"))
    conditions = pd.DataFrame(read_table("live_conditions"))

    gender, top_conditions, latest = [], [], []
    if not patients.empty:
        gender = _counts(patients["gender"].fillna("unknown").value_counts())
        cols = ["name", "gender", "birth_date", "last_updated"]
        latest = patients[cols].head(10).astype(object).where(patients[cols].head(10).notna(), None).to_dict(orient="records")
    if not conditions.empty:
        top_conditions = _counts(
            conditions["condition_name"].fillna("Unspecified").value_counts().head(8)
        )

    return {
        "patients": len(patients),
        "conditions": len(conditions),
        "gender": gender,
        "top_conditions": top_conditions,
        "latest_patients": latest,
        "last_refresh": STATE["last_refresh"],
        "last_error": STATE["last_error"],
    }