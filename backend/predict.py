import json
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

MODEL_DIR = Path(__file__).parent / "models"
router = APIRouter(prefix="/api/predict", tags=["prediction"])
_cache = {}

LABELS = {
    "age": "Age", "sex": "Sex", "cp": "Chest pain type",
    "trestbps": "Resting blood pressure", "chol": "Cholesterol",
    "fbs": "Fasting blood sugar", "restecg": "Resting ECG",
    "thalach": "Max heart rate", "exang": "Exercise-induced angina",
    "oldpeak": "ST depression", "slope": "ST slope",
    "ca": "Major vessels (0-3)", "thal": "Thalassemia test",
}


def load():
    """Load the trained model once and keep it in memory."""
    if not _cache:
        model_path = MODEL_DIR / "heart_model.joblib"
        info_path = MODEL_DIR / "metrics.json"
        if not model_path.exists() or not info_path.exists():
            raise HTTPException(503, "Model not trained yet. Run train_model.py first.")
        _cache["model"] = joblib.load(model_path)
        _cache["info"] = json.loads(info_path.read_text())
    return _cache["model"], _cache["info"]


class Patient(BaseModel):
    age: int = Field(ge=1, le=120)
    sex: int = Field(ge=0, le=1)
    cp: int = Field(ge=1, le=4)
    trestbps: int = Field(ge=50, le=250)
    chol: int = Field(ge=100, le=600)
    fbs: int = Field(ge=0, le=1)
    restecg: int = Field(ge=0, le=2)
    thalach: int = Field(ge=50, le=250)
    exang: int = Field(ge=0, le=1)
    oldpeak: float = Field(ge=0, le=10)
    slope: int = Field(ge=1, le=3)
    ca: Optional[int] = Field(default=None, ge=0, le=3)
    thal: Optional[int] = None

    @field_validator("thal")
    @classmethod
    def check_thal(cls, v):
        if v is not None and v not in (3, 6, 7):
            raise ValueError("thal must be 3, 6 or 7")
        return v


def explain(model, row, medians, features, base):
    """What-if explanation: replace each value with the typical value
    and see how much the risk changes."""
    out = []
    for f in features:
        if pd.isna(row.iloc[0][f]):
            continue
        alt = row.copy()
        alt[f] = medians[f]
        p = float(model.predict_proba(alt)[0, 1])
        out.append({
            "feature": f,
            "label": LABELS[f],
            "value": float(row.iloc[0][f]),
            "effect": round((base - p) * 100, 1),
        })
    out.sort(key=lambda d: abs(d["effect"]), reverse=True)
    return out[:4]


@router.get("/info")
def info():
    """Model name, features and evaluation results."""
    _, meta = load()
    return meta


@router.post("")
def predict(patient: Patient):
    model, meta = load()
    features = meta["features"]
    row = pd.DataFrame([patient.model_dump()])[features].astype(float)

    risk = float(model.predict_proba(row)[0, 1])
    level = "Low" if risk < 0.33 else "Moderate" if risk < 0.66 else "High"
    medians = {f: meta["feature_ranges"][f]["median"] for f in features}

    return {
        "risk_percent": round(risk * 100, 1),
        "level": level,
        "model": meta["best_model"],
        "top_factors": explain(model, row, medians, features, risk),
        "disclaimer": "Decision support only. This is not a medical diagnosis.",
    }