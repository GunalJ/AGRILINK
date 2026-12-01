"""FastAPI application entrypoint for AgriLink."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import get_settings
from backend.app.database import SessionLocal, init_db
from backend.app.db_seed import seed_initial_data
from backend.app.routers import (
    farmers,
    finance,
    iot,
    logistics,
    market,
    marketplace,
    produce,
    traceability,
)
from backend.app.utils.logger import get_logger

settings = get_settings()
logger = get_logger("agrilink.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and seed baseline demo entities on startup."""
    logger.info("Initializing AgriLink database and seeding baseline records...")
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield
    logger.info("Shutting down AgriLink API.")


app = FastAPI(
    title="AgriLink API",
    description="AI-, IoT-, and Blockchain-Enabled Agricultural Supply-Chain Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_V1_PREFIX
app.include_router(farmers.router, prefix=prefix)
app.include_router(produce.router, prefix=prefix)
app.include_router(market.router, prefix=prefix)
app.include_router(iot.router, prefix=prefix)
app.include_router(marketplace.router, prefix=prefix)
app.include_router(logistics.router, prefix=prefix)
app.include_router(finance.router, prefix=prefix)
app.include_router(traceability.router, prefix=prefix)


@app.get("/health", tags=["System"])
def health_check() -> dict:
    """Health check endpoint for load balancers and Docker containers."""
    return {"status": "healthy", "service": settings.APP_NAME, "environment": settings.APP_ENV}
