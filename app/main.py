from contextlib import asynccontextmanager
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.ai import router as ai_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.demo import router as demo_router
from app.api.goals import router as goals_router
from app.api.planning import router as planning_router
from app.api.transactions import router as transactions_router
from app.core.config import settings
from app.db.database import Base, engine
from app.services.jobs import weekly_batch_job

scheduler: Optional[BackgroundScheduler] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler
    Base.metadata.create_all(bind=engine)

    if settings.enable_scheduler:
        scheduler = BackgroundScheduler(timezone="UTC")
        scheduler.add_job(
            weekly_batch_job,
            trigger="cron",
            day_of_week="sun",
            hour=3,
            minute=0,
            id="weekly_analysis_job",
            replace_existing=True,
        )
        scheduler.start()

    yield

    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title=settings.app_name,
    version="1.0.0-mvp",
    description="Hackathon MVP: Smart Spending Intelligence Platform",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return FileResponse("static/index.html")


app.include_router(auth_router, prefix="/api/v1")
app.include_router(transactions_router, prefix="/api/v1")
app.include_router(goals_router, prefix="/api/v1")
app.include_router(planning_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")
