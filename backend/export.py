from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import text

from analytics import build_where
from auth import require_roles
from live_store import engine

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/admissions.csv")
def export_admissions(
    condition: Optional[str] = None,
    year: Optional[int] = None,
    gender: Optional[str] = None,
    user=Depends(require_roles("admin", "analyst")),
):
    """Download admissions as CSV. Patient names are left out for privacy."""
    where, params = build_where(condition, year, gender)
    df = pd.read_sql(text(f"SELECT * FROM admissions {where}"), engine, params=params)
    df = df.drop(columns=["name"], errors="ignore")
    return Response(
        df.to_csv(index=False),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=admissions_export.csv"},
    )