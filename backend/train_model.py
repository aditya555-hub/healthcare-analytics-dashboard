import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "heart_disease.csv"
MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_DIR.mkdir(exist_ok=True)

FEATURES = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
            "thalach", "exang", "oldpeak", "slope", "ca", "thal"]


def load_data():
    """Load the UCI Heart Disease data (downloaded once, then cached)."""
    if DATA_PATH.exists():
        return pd.read_csv(DATA_PATH)
    from ucimlrepo import fetch_ucirepo
    ds = fetch_ucirepo(id=45)
    df = ds.data.features.copy()
    df["num"] = ds.data.targets["num"]
    df.to_csv(DATA_PATH, index=False)
    return df


df = load_data()
print("Rows:", len(df), "| Columns:", len(df.columns))
print("Missing values per column:")
print(df[FEATURES].isnull().sum()[lambda s: s > 0])

# Turn 0-4 into: 0 = no disease, 1 = disease
y = (df["num"] > 0).astype(int)
X = df[FEATURES]
print("\nClass balance (0 = healthy, 1 = disease):")
print(y.value_counts().to_string())

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)


def make(model, scale):
    """A pipeline fills missing values, scales (if needed), then predicts."""
    steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("model", model))
    return Pipeline(steps)


models = {
    "Logistic Regression": make(LogisticRegression(max_iter=1000), True),
    "Random Forest": make(RandomForestClassifier(n_estimators=300, random_state=42), False),
}
try:
    from xgboost import XGBClassifier
    models["XGBoost"] = make(
        XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05,
                      eval_metric="logloss", random_state=42), False)
except Exception as e:
    print("\nXGBoost not available, skipping it:", e)

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
results, fitted = [], {}

for name, pipe in models.items():
    cv_auc = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc").mean()
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    proba = pipe.predict_proba(X_test)[:, 1]
    fitted[name] = pipe
    results.append({
        "model": name,
        "cv_auc": round(float(cv_auc), 3),
        "accuracy": round(float(accuracy_score(y_test, pred)), 3),
        "precision": round(float(precision_score(y_test, pred)), 3),
        "recall": round(float(recall_score(y_test, pred)), 3),
        "f1": round(float(f1_score(y_test, pred)), 3),
        "roc_auc": round(float(roc_auc_score(y_test, proba)), 3),
    })

table = pd.DataFrame(results)
print("\nModel comparison (test set = %d patients):" % len(y_test))
print(table.to_string(index=False))

# Choose the model with the best cross-validated ROC-AUC
best_name = table.sort_values("cv_auc", ascending=False).iloc[0]["model"]
best = fitted[best_name]
tn, fp, fn, tp = confusion_matrix(y_test, best.predict(X_test)).ravel()
print(f"\nBest model: {best_name}")
print(f"Confusion matrix -> true negative {tn}, false positive {fp}, "
      f"false negative {fn}, true positive {tp}")

joblib.dump(best, MODEL_DIR / "heart_model.joblib")

summary = {
    "best_model": best_name,
    "features": FEATURES,
    "train_rows": int(len(X_train)),
    "test_rows": int(len(X_test)),
    "results": results,
    "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    "feature_ranges": {
        c: {"min": float(X[c].min()), "max": float(X[c].max()), "median": float(X[c].median())}
        for c in FEATURES
    },
}
(MODEL_DIR / "metrics.json").write_text(json.dumps(summary, indent=2))

sample = X_test.iloc[[0]]
risk = best.predict_proba(sample)[0, 1]
print(f"\nSample patient: predicted risk {risk:.0%}, actual label {int(y_test.iloc[0])}")
print("Saved model and metrics in the 'models' folder.")