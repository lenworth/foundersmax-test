"""In-memory trace store for agent reasoning logs."""

from __future__ import annotations

import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TraceStep:
    step_id: str
    step_type: str  # llm_call, tool_call, tool_result, decision, retry, error
    timestamp: str
    content: dict[str, Any]
    duration_ms: float | None = None
    tokens: dict[str, int] | None = None


@dataclass
class AgentTrace:
    trace_id: str
    session_id: str
    started_at: str
    ended_at: str | None = None
    status: str = "running"  # running, completed, failed
    steps: list[TraceStep] = field(default_factory=list)
    total_tokens: int = 0
    total_latency_ms: float = 0
    final_decision: str | None = None
    customer_email: str | None = None
    order_id: str | None = None


class TraceStore:
    def __init__(self) -> None:
        self._traces: dict[str, AgentTrace] = {}
        self._lock = threading.Lock()

    def create_trace(self, session_id: str) -> AgentTrace:
        trace = AgentTrace(
            trace_id=str(uuid.uuid4()),
            session_id=session_id,
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._traces[trace.trace_id] = trace
        return trace

    def add_step(
        self,
        trace_id: str,
        step_type: str,
        content: dict[str, Any],
        duration_ms: float | None = None,
        tokens: dict[str, int] | None = None,
    ) -> TraceStep:
        step = TraceStep(
            step_id=str(uuid.uuid4()),
            step_type=step_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            content=content,
            duration_ms=duration_ms,
            tokens=tokens,
        )
        with self._lock:
            trace = self._traces.get(trace_id)
            if trace:
                trace.steps.append(step)
                if tokens:
                    trace.total_tokens += tokens.get("total", 0)
                if duration_ms:
                    trace.total_latency_ms += duration_ms
        return step

    def finalize_trace(
        self,
        trace_id: str,
        status: str,
        final_decision: str | None = None,
        customer_email: str | None = None,
        order_id: str | None = None,
    ) -> None:
        with self._lock:
            trace = self._traces.get(trace_id)
            if trace:
                trace.status = status
                trace.ended_at = datetime.now(timezone.utc).isoformat()
                trace.final_decision = final_decision
                if customer_email:
                    trace.customer_email = customer_email
                if order_id:
                    trace.order_id = order_id

    def get_trace(self, trace_id: str) -> dict[str, Any] | None:
        with self._lock:
            trace = self._traces.get(trace_id)
            return asdict(trace) if trace else None

    def list_traces(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            traces = sorted(
                self._traces.values(),
                key=lambda t: t.started_at,
                reverse=True,
            )
            return [asdict(t) for t in traces[:limit]]


trace_store = TraceStore()
