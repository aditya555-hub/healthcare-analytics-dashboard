import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from analytics import router as analytics_router
from auth import get_current_user, init_users, require_roles
from auth import router as auth_router
from export import router as export_router
from live_store import STATE, live_overview, read_table, safe_refresh
from predict import router as predict_router


async def auto_refresh():
    """Background task: fetch new FHIR data every 60 seconds."""
    while True:
        await asyncio.to_thread(safe_refresh)
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    init_users()
    task = asyncio.create_task(auto_refresh())
    yield
    task.cancel()


app = FastAPI(title="Healthcare Analytics Dashboard API", version="0.5.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logged_in = [Depends(get_current_user)]

app.include_router(auth_router)  # login is public
app.include_router(analytics_router, dependencies=logged_in)
app.include_router(predict_router, dependencies=[Depends(require_roles("admin", "doctor"))])
app.include_router(export_router)  # has its own role check


@app.get("/")
def root():
    return {"message": "Healthcare Analytics API is running"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/live/refresh", dependencies=logged_in)
def live_refresh():
    result = safe_refresh()
    return result or {"error": STATE["last_error"]}


@app.get("/api/live/overview", dependencies=logged_in)
def live_summary():
    return live_overview()


@app.get("/api/live/patients", dependencies=logged_in)
def live_patients():
    return read_table("live_patients")


@app.get("/api/live/conditions", dependencies=logged_in)
def live_conditions():
    return read_table("live_conditions")