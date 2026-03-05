import logging
import os
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, engine, SessionLocal
from app.models import User, UserRole
from app.auth import hash_password
from app.routers import auth, users, branches

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

os.makedirs("data", exist_ok=True)


def init_db():
    """Create tables and default admin user on first run."""
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == settings.admin_username).first():
            admin = User(
                username=settings.admin_username,
                hashed_password=hash_password(settings.admin_password),
                role=UserRole.admin,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            logger.info(f"Created admin user: {settings.admin_username}")
    finally:
        db.close()


def run_feishu_fetch():
    """Daily scheduled job to refresh branch data."""
    import subprocess, sys
    logger.info("Running scheduled Feishu data fetch...")
    result = subprocess.run(
        [sys.executable, "scripts/fetch_data.py"],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        logger.info("Feishu data fetch completed successfully")
    else:
        logger.error(f"Feishu data fetch failed: {result.stderr}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    settings = get_settings()
    if settings.feishu_app_id:
        scheduler = BackgroundScheduler()
        # Run daily at 09:00 Bangkok time (UTC+7 = 02:00 UTC)
        scheduler.add_job(run_feishu_fetch, "cron", hour=2, minute=0, timezone="UTC")
        scheduler.start()
        logger.info("Scheduler started: daily Feishu sync at 09:00 Bangkok time")
        app.state.scheduler = scheduler
    else:
        logger.warning("FEISHU_APP_ID not set, scheduler disabled")
        app.state.scheduler = None

    yield

    if getattr(app.state, "scheduler", None):
        app.state.scheduler.shutdown()


app = FastAPI(
    title="Flash Express Dashboard",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(branches.router, prefix="/api/branches", tags=["Branches"])


# ── Serve frontend ────────────────────────────────────
STATIC_DIR = os.path.join(os.path.dirname(__file__), "../static")

if os.path.exists(STATIC_DIR):
    app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend(full_path: str):
    index = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index):
        return FileResponse(index)
    return {"message": "Flash Express Dashboard API", "docs": "/api/docs"}
