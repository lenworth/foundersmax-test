"""FastAPI server for the refund support agent."""

from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent.graph import run_agent
from app.database import list_customers_summary
from app.trace_store import trace_store

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.getenv("OPENAI_API_KEY"):
        print("WARNING: OPENAI_API_KEY not set. Agent will fail on chat requests.")
    yield


app = FastAPI(
    title="FoundersMax Refund Agent API",
    description="AI customer support agent for e-commerce refund processing",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory chat sessions
_sessions: dict[str, list[dict[str, str]]] = {}


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    trace_id: str
    decision: str


class HealthResponse(BaseModel):
    status: str
    openai_configured: bool


@app.get("/api/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        openai_configured=bool(os.getenv("OPENAI_API_KEY")),
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY not configured. Set it in backend/.env",
        )

    session_id = req.session_id or str(uuid.uuid4())
    history = _sessions.get(session_id, [])

    try:
        result = run_agent(session_id, req.message, history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {e}") from e

    history.append({"role": "user", "content": req.message})
    history.append({"role": "assistant", "content": result["response"]})
    _sessions[session_id] = history

    return ChatResponse(
        response=result["response"],
        session_id=session_id,
        trace_id=result["trace_id"],
        decision=result["decision"],
    )


@app.get("/api/traces")
async def list_traces(limit: int = 50) -> list[dict[str, Any]]:
    return trace_store.list_traces(limit=limit)


@app.get("/api/traces/{trace_id}")
async def get_trace(trace_id: str) -> dict[str, Any]:
    trace = trace_store.get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@app.get("/api/customers")
async def get_customers() -> list[dict[str, Any]]:
    return list_customers_summary()


@app.post("/api/sessions/{session_id}/reset")
async def reset_session(session_id: str):
    _sessions.pop(session_id, None)
    return {"status": "reset", "session_id": session_id}
