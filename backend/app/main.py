"""FastAPI application initialization and middleware configuration."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.api.v1.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle event handler for startup and shutdown procedures."""
    # Ensure local storage directories exist safely
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    try:
        from backend.app.models import Base
        from backend.app.db.session import engine
        from sqlalchemy import text
        Base.metadata.create_all(bind=engine)
        with engine.connect() as conn:
            try:
                conn.execute(text("ALTER TABLE users ADD COLUMN institution_code VARCHAR(100)"))
                conn.commit()
            except Exception:
                pass
            try:
                conn.execute(text("ALTER TABLE users ADD COLUMN designation VARCHAR(150)"))
                conn.commit()
            except Exception:
                pass
    except Exception as e:
        import logging
        logging.getLogger("uvicorn.error").warning(f"Schema auto-init notice: {e}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "AI BASED AUTOMATIC QUESTION PAPER DIFFICULTY ANALYZER API. "
        "Provides Bloom's Taxonomy classification, difficulty estimation, "
        "and administrative reporting for academic institutions."
    ),
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS Middleware
cors_origins = list(settings.CORS_ORIGINS) if isinstance(settings.CORS_ORIGINS, list) else [settings.CORS_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=r"^https:\/\/.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
# Fallback alias: mount without prefix so direct root calls (e.g. /auth/register, /auth/login) succeed
app.include_router(api_router)



@app.get("/", tags=["Root"])
async def root():
    """Service root endpoint providing API discovery links."""
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online",
        "documentation": "/docs",
        "api_v1": settings.API_V1_PREFIX,
    }


@app.get("/health", tags=["Root"])
def root_health():
    """Convenience alias for health monitoring."""
    from backend.app.api.v1.endpoints.health import check_health
    from backend.app.db.session import SessionLocal
    db = SessionLocal()
    try:
        return check_health(db=db)
    finally:
        db.close()

