"""FastAPI service exposing the agent."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .service import build_service

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.service = build_service()
    yield


app = FastAPI(title="PolicyPilot", version="1.0.0", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Source(BaseModel):
    id: int
    source: str
    section: str
    snippet: str


class AskResponse(BaseModel):
    answer: str
    grounded: bool
    sources: list[Source]
    trace: list[str]


@app.get("/health")
def health():
    svc = app.state.service
    return {
        "status": "ok",
        "chunks": len(svc.retriever.chunks),
        "documents": sorted({c.source for c in svc.retriever.chunks}),
        "embedding_backend": svc.settings.embedding_backend,
        "llm_provider": svc.settings.llm_provider,
    }


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    return app.state.service.ask(req.question)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
