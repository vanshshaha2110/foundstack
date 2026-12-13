from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.core.middleware import RequestContextAndRateLimitMiddleware
import app.models.entities  # noqa: F401
from app.api.routes import (
    auth,
    startups,
    requests,
    knowledge,
    meetings,
    decisions,
    tasks,
    memory_and_audit,
)
from app.seed import seed_aditya_demo


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database schema is initialized
    Base.metadata.create_all(bind=engine)
    if (
        settings.env != "test"
        and os.getenv("SEED_DEMO_DATA", "false").lower() == "true"
    ):
        db = SessionLocal()
        try:
            seed_aditya_demo(db=db, run_initial_workflow=True, run_benchmark=True)
        finally:
            db.close()
    yield


app = FastAPI(
    title="FoundStack API — Multi-Agent AI SaaS Platform for Solopreneurs",
    description=(
        "Virtual AI executive team (CTO, CFO, Product Manager, CMO + CEO, Sales, HR) "
        "with Orchestration, Deterministic Budget & Timeline Tools, Explainable Conflict Detection, "
        "Bounded Executive Meetings, Approval Gates, RAG Knowledge Base, Organizational Memory, Proactive Risk Checks, and Research Benchmarks."
    ),
    version=settings.version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestContextAndRateLimitMiddleware)

app.include_router(auth.router)
app.include_router(startups.router)
app.include_router(requests.router)
app.include_router(knowledge.router)
app.include_router(meetings.router)
app.include_router(decisions.router)
app.include_router(tasks.router)
app.include_router(memory_and_audit.router)


@app.get("/health", tags=["Health & Diagnostics"])
def health_check():
    return {
        "status": "healthy",
        "product": "FoundStack",
        "tagline": "Build a Company Before You Build a Team.",
        "version": settings.version,
        "configuration": settings.get_active_provider_info(),
    }
