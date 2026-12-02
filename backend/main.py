from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.routes.projects import router as projects_router
from backend.database.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the workflow database once when the API starts."""
    init_db()
    yield


app = FastAPI(
    title="Multi-Agent Software Development Workflow",
    description="Planner → human plan approval → coder → tests → human review/refinement.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "multi-agent-dev-workflow"}


app.include_router(projects_router)
