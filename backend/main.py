import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from analytics import router as analytics_router
from predict import router as predict_router
from live_store import live_overview, read_table, safe_refresh, STATE


async def auto_refresh():
    """Background task: fetch new FHIR data every 60 seconds."""
    while True:
        await asyncio.to_thread(safe_refresh)
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(auto_refresh())
    yield
    task.cancel()


app = FastAPI(title="Healthcare Analytics Dashboard API", version="0.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analytics_router)
app.include_router(predict_router)


@app.get("/")
def root():
    return {"message": "Healthcare Analytics API is running"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/live/refresh")
def live_refresh():
    """Fetch fresh data from the FHIR server now."""
    result = safe_refresh()
    return result or {"error": STATE["last_error"]}


@app.get("/api/live/overview")
def live_summary():
    return live_overview()


@app.get("/api/live/patients")
def live_patients():
    return read_table("live_patients")


@app.get("/api/live/conditions")
def live_conditions():
    return read_table("live_conditions")