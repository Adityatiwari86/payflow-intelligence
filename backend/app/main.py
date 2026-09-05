"""PayFlow Intelligence FastAPI application."""

import os
import sys
from pathlib import Path

# Add the backend directory and its parent to path
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "app") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "app"))

db_dir = PROJECT_ROOT / "app" / "db"
if str(db_dir) not in sys.path:
    sys.path.insert(0, str(db_dir))

from db import models as db_models
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine

# Create database engine (absolute path so CWD never changes the database file)
def _resolve_db_url() -> str:
    env = os.getenv("DATABASE_URL")
    if env:
        if env.startswith("sqlite:///") and not os.path.isabs(env[len("sqlite:///"):]):
            rel = env[len("sqlite:///"):]
            abs_path = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", rel)
            )
            return "sqlite:///" + abs_path
        return env
    # NOTE: backend/app/main.py -> backend/payflow.db (same file the services use)
    abs_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "payflow.db")
    )
    return "sqlite:///" + abs_path


database_url = _resolve_db_url()
engine = create_engine(database_url)

db_models.Base.metadata.create_all(bind=engine)


# ──────────────────────────────────────────────────────────────────────
# Seed minimal catalog + demo customer (idempotent, safe on every boot)
# ──────────────────────────────────────────────────────────────────────
def _seed_catalog() -> None:
    from sqlalchemy import text as sql_text

    with engine.begin() as conn:
        conn.execute(
            sql_text(
                "INSERT OR IGNORE INTO customers "
                "(id, email, name, typical_budget, price_sensitivity, preferred_categories, preferred_brands, created_at) "
                "VALUES ('cust-001', 'demo@payflow.in', 'Admin User', 5000, 0.5, "
                "'[\"headphones\",\"speakers\"]', '[]', datetime('now'))"
            )
        )
        for pid, name, cat, price, rating in (
            ("prod-001", "Wireless Gaming Headphones", "headphones", 480000, 4.5),
            ("prod-002", "Bluetooth Headset", "headphones", 350000, 4.2),
            ("prod-004", "Sports Headphones", "headphones", 250000, 4.3),
            ("prod-005", "Noise Canceling Headphones", "headphones", 850000, 4.6),
        ):
            conn.execute(
                sql_text(
                    "INSERT OR IGNORE INTO products "
                    "(id, name, category, brand, price, attributes, rating, inventory, created_at) "
                    "VALUES (:id, :name, :cat, 'PayFlow', :price, '{}', :rating, 10, datetime('now'))"
                ),
                {"id": pid, "name": name, "cat": cat, "price": price, "rating": rating},
            )


_seed_catalog()

app = FastAPI(
    title="PayFlow Intelligence API",
    description="AI-native Commerce-to-Finance Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from api import ai, commerce, finance, payments

app.include_router(commerce.router, prefix="/api/v1", tags=["commerce"])
app.include_router(payments.router, prefix="/api/v1", tags=["payments"])
app.include_router(finance.router, prefix="/api/v1/finance", tags=["finance"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["ai"])


@app.get("/")
async def root():
    if _DIST.exists():
        return FileResponse(_DIST / "index.html")
    return {"message": "PayFlow Intelligence API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    try:
        from db.session import get_db
        from sqlalchemy import text as sql_text

        db = next(get_db())
        db.execute(sql_text("SELECT 1"))
        db.close()
        return {"status": "ready", "database": "connected"}
    except Exception as e:
        return {"status": "not ready", "database": "error", "detail": str(e)}


@app.get("/live")
async def liveness_check():
    return {"status": "alive"}


# --- Serve the built frontend SPA in production (single-service deploy) ---
# The Vite build output lives at <project>/frontend/dist. When present we serve
# it from the same origin as the API, so no CORS / proxy config is needed.
# Local dev (Vite on :5173) is unaffected because dist/ is not built there.
from fastapi.responses import FileResponse

_DIST = PROJECT_ROOT.parent / "frontend" / "dist"


@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        return {"detail": "Not found"}
    candidate = _DIST / full_path
    if _DIST.exists() and candidate.is_file():
        return FileResponse(candidate)
    if _DIST.exists():
        return FileResponse(_DIST / "index.html")
    return {"detail": "Frontend not built. Run `npm run build` in frontend/."}
