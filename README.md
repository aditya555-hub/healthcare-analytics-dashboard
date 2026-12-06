# Healthcare Analytics Dashboard

B.Tech final year project by Aditya Pandey.

A full-stack web application that analyzes hospital admission data, monitors live data from an HL7 FHIR server, and estimates heart disease risk with machine learning.

## Features

- **Analytics:** KPI cards, trend and distribution charts, and filters by condition, year and gender
- **Live Monitor:** patient and condition records fetched from a public HL7 FHIR server every 60 seconds and refreshed on screen
- **Risk Prediction:** heart disease risk estimate with the factors that influenced it, and a model comparison table
- **Security:** JWT login, bcrypt-hashed passwords, and role-based access (admin, doctor, analyst)
- **Export:** CSV download without patient names, for admin and analyst roles
- **Testing:** 13 automated tests (pytest) and a manual test table

## Screenshots

**Login**

<img src="docs/screenshots/01-login.png" alt="Login page" width="600">

**Analytics dashboard**

<img src="docs/screenshots/02-analytics.png" alt="Analytics dashboard" width="800">

**Live Monitor (HL7 FHIR)**

<img src="docs/screenshots/04-live.png" alt="Live Monitor" width="800">

**Risk prediction**

<img src="docs/screenshots/05-predict.png" alt="Risk prediction" width="800">

**Automated tests**

<img src="docs/screenshots/07-tests.png" alt="Test results" width="700">

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | React (Vite), Tailwind CSS, Recharts, Axios |
| Backend | FastAPI, Uvicorn, SQLAlchemy, SQLite, Pandas |
| Machine learning | scikit-learn, XGBoost, joblib |
| Security | python-jose (JWT), bcrypt |
| Testing | pytest, httpx |

## Data sources

| Data | Source | Used for |
|---|---|---|
| Hospital admissions (about 55,500 synthetic records) | Kaggle: prasad22/healthcare-dataset | Analytics |
| Live patients and conditions | HAPI FHIR public test server (hapi.fhir.org) | Live Monitor |
| Heart Disease (303 patients) | UCI Machine Learning Repository, downloaded by the training script | Risk prediction |

## Architecture

```
Kaggle CSV ──► Pandas cleaning ──► SQLite ──► FastAPI ──► React (Analytics)
FHIR server ─► background fetch every 60 s ─► SQLite ─► FastAPI ─► React (Live Monitor)
UCI heart data ─► scikit-learn / XGBoost ─► saved model ─► FastAPI ─► React (Risk Prediction)
```

## Setup

1. Clone the repository:
   ```
   git clone https://github.com/aditya555-hub/healthcare-analytics-dashboard.git
   cd healthcare-analytics-dashboard
   ```
2. Download `healthcare_dataset.csv` from Kaggle (prasad22/healthcare-dataset) and place it in the `data` folder.
3. Backend:
   ```
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python clean_and_load.py
   python train_model.py
   python -m uvicorn main:app --reload
   ```
4. Frontend, in a second terminal:
   ```
   cd frontend
   npm install
   npm run dev
   ```
5. Open http://localhost:5173

## Demo logins

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Everything, including export |
| doctor | doctor123 | Analytics, Live Monitor, Risk Prediction |
| analyst | analyst123 | Analytics, Live Monitor, CSV export |

These accounts are for demonstration only.

## Run the tests

```
cd backend
python -m pytest -v
```

## Ethics and limitations

- Only synthetic or public datasets are used. No real patient data is involved.
- The prediction is decision support, not a medical diagnosis.
- The risk model was trained on 303 patients, so it needs validation on larger data.
- Demo passwords are fixed, and a production system would add registration, HTTPS and a secrets vault.
- The live data comes from a public sandbox with synthetic records.

## Future work

WebSocket streaming, SHAP explanations, PostgreSQL, password reset, and deployment.