from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from fhir_client import fetch_conditions, fetch_patients

DB_PATH = Path(__file__).parent / "healthcare.db"
engine = create_engine(f"sqlite:///{DB_PATH}")


def refresh_live_data(count=50):
    """Pull fresh data from the FHIR API and store it locally."""
    patients = pd.DataFrame(fetch_patients(count))
    conditions = pd.DataFrame(fetch_conditions(count))

    patients.to_sql("live_patients", engine, if_exists="replace", index=False)
    conditions.to_sql("live_conditions", engine, if_exists="replace", index=False)

    return {
        "patients_saved": len(patients),
        "conditions_saved": len(conditions),
    }


def read_table(table_name):
    """Read a table and return it as a list of dictionaries."""
    try:
        df = pd.read_sql(f"SELECT * FROM {table_name}", engine)
    except Exception:
        return []
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict(orient="records")