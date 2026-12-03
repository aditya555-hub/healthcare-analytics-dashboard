from typing import Optional

import pandas as pd
from fastapi import APIRouter
from sqlalchemy import text

from live_store import engine

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def build_where(condition, year, gender):
    """Build a safe SQL WHERE clause from the selected filters."""
    clauses, params = [], {}
    if condition:
        clauses.append("medical_condition = :condition")
        params["condition"] = condition
    if year:
        clauses.append("admission_year = :year")
        params["year"] = year
    if gender:
        clauses.append("gender = :gender")
        params["gender"] = gender
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    return where, params


def run(sql, params=None):
    df = pd.read_sql(text(sql), engine, params=params or {})
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@router.get("/filters")
def filters():
    """Options for the dropdown filters."""
    return {
        "conditions": [r["v"] for r in run("SELECT DISTINCT medical_condition AS v FROM admissions ORDER BY v")],
        "years": [r["v"] for r in run("SELECT DISTINCT admission_year AS v FROM admissions ORDER BY v")],
        "genders": [r["v"] for r in run("SELECT DISTINCT gender AS v FROM admissions ORDER BY v")],
    }


@router.get("/overview")
def overview(
    condition: Optional[str] = None,
    year: Optional[int] = None,
    gender: Optional[str] = None,
):
    """KPIs and chart data, filtered by condition, year and gender."""
    where, p = build_where(condition, year, gender)

    kpis = run(
        "SELECT COUNT(*) AS total_admissions, "
        "ROUND(AVG(age),1) AS avg_age, "
        "ROUND(AVG(length_of_stay),1) AS avg_stay, "
        "ROUND(AVG(billing_amount),0) AS avg_bill, "
        f"ROUND(SUM(billing_amount),0) AS total_billing FROM admissions {where}",
        p,
    )[0]

    def group(column, alias="name", order="value DESC"):
        return run(
            f"SELECT {column} AS {alias}, COUNT(*) AS value "
            f"FROM admissions {where} GROUP BY {column} ORDER BY {order}",
            p,
        )

    trend = run(
        "SELECT printf('%04d-%02d', admission_year, admission_month) AS period, "
        f"COUNT(*) AS admissions FROM admissions {where} "
        "GROUP BY admission_year, admission_month ORDER BY admission_year, admission_month",
        p,
    )

    return {
        "kpis": kpis,
        "by_condition": group("medical_condition"),
        "by_age_group": group("age_group", order="name"),
        "by_insurance": group("insurance_provider"),
        "by_admission_type": group("admission_type"),
        "trend": trend,
    }