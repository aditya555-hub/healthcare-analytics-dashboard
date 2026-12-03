from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from analytics import router as analytics_router
from live_store import read_table, refresh_live_data

app = FastAPI(title="Healthcare Analytics Dashboard API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analytics_router)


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