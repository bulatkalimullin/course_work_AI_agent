"""Entrypoint for coursework agent (FastAPI + CLI)."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from coursework_agent.graph import RuntimeConfig, RuntimeDeps, build_graph
from coursework_agent.services import (
    DocxExporter,
    InMemoryVectorStore,
    QualityEvaluator,
    RetryPolicy,
    YandexLLMClient,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("coursework_agent.app")


def _validate_runtime_env() -> None:
    state_backend = os.getenv("STATE_BACKEND", "memory").strip().lower()
    if state_backend == "redis":
        redis_url = (os.getenv("REDIS_URL") or "").strip()
        redis_host = (os.getenv("REDIS_HOST") or "").strip()
        if not redis_url and not redis_host:
            raise RuntimeError(
                "STATE_BACKEND=redis requires REDIS_URL or REDIS_HOST/REDIS_PORT in .env."
            )
    database_url = (os.getenv("DATABASE_URL") or "").strip()
    postgres_host = (os.getenv("POSTGRES_HOST") or "").strip()
    if not database_url and not postgres_host:
        logger.warning(
            "DATABASE_URL/POSTGRES_HOST not set: pgvector backend may be unavailable."
        )


def _build_deps(output_dir: str = "outputs", trace_emitter=None) -> RuntimeDeps:
    _validate_runtime_env()
    return RuntimeDeps(
        llm_client=YandexLLMClient.from_env(),
        vector_store=InMemoryVectorStore(),
        retry_policy=RetryPolicy(),
        quality_evaluator=QualityEvaluator(),
        docx_exporter=DocxExporter(),
        config=RuntimeConfig(output_dir=output_dir),
        trace_emitter=trace_emitter,
    )


async def run_coursework(
    topic: str,
    requirements: str,
    university_format: str,
    target_pages_min: int = 10,
    target_pages_max: int = 10,
    trace_emitter=None,
) -> dict[str, Any]:
    logger.info(
        "Run requested | topic=%s | format=%s | requirements_len=%s",
        topic,
        university_format,
        len(requirements or ""),
    )
    deps = _build_deps(trace_emitter=trace_emitter)
    graph = build_graph(deps)
    initial_state = {
        "topic": topic,
        "requirements": requirements,
        "university_format": university_format,
        "global_retry_budget": deps.config.global_retry_budget,
        "node_attempts": {},
        "visited_transitions": [],
        "run_status": "running",
        "target_pages_min": target_pages_min,
        "target_pages_max": target_pages_max,
    }
    result = await graph.ainvoke(initial_state)
    logger.info(
        "Run finished | topic=%s | quality=%s | docx=%s",
        topic,
        result.get("quality_score"),
        result.get("output_docx_path"),
    )
    return dict(result)


class GenerateRequest(BaseModel):
    topic: str = Field(min_length=3)
    requirements: str = Field(default="Академический стиль и обоснованные выводы")
    university_format: str = Field(default="ГОСТ")
    target_pages_min: int = Field(default=10, ge=5, le=80)
    target_pages_max: int = Field(default=10, ge=5, le=80)


app = FastAPI(title="Coursework Agent")
app.mount("/static", StaticFiles(directory="static"), name="static")
chat_sessions: dict[str, list[dict[str, str]]] = {}


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    history: list[dict[str, str]]


@dataclass
class RunContext:
    run_id: str
    task: asyncio.Task[None]
    active: bool = True


class SessionRunManager:
    def __init__(self) -> None:
        self._runs: dict[str, RunContext] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _lock_for(self, session_id: str) -> asyncio.Lock:
        if session_id not in self._locks:
            self._locks[session_id] = asyncio.Lock()
        return self._locks[session_id]

    async def start_run(self, session_id: str, run_id: str, task_factory) -> RunContext | None:
        async with self._lock_for(session_id):
            current = self._runs.get(session_id)
            if current and not current.task.done():
                logger.warning(
                    "Run rejected by policy | session_id=%s | active_run_id=%s",
                    session_id,
                    current.run_id,
                )
                return None
            task = asyncio.create_task(task_factory())
            context = RunContext(run_id=run_id, task=task, active=True)
            self._runs[session_id] = context
            logger.info("Run accepted | session_id=%s | run_id=%s", session_id, run_id)
            return context

    async def cancel_run(self, session_id: str) -> bool:
        async with self._lock_for(session_id):
            context = self._runs.get(session_id)
            if not context or context.task.done():
                logger.info("Cancel ignored | session_id=%s | no_active_run=true", session_id)
                return False
            context.task.cancel()
            logger.info("Cancel requested | session_id=%s | run_id=%s", session_id, context.run_id)
            return True

    async def clear_if_match(self, session_id: str, run_id: str) -> None:
        async with self._lock_for(session_id):
            context = self._runs.get(session_id)
            if context and context.run_id == run_id:
                context.active = False
                self._runs.pop(session_id, None)
                logger.info("Run cleared | session_id=%s | run_id=%s", session_id, run_id)


run_manager = SessionRunManager()


@app.post("/coursework/generate")
async def generate_coursework(payload: GenerateRequest) -> dict[str, Any]:
    pages_min = min(payload.target_pages_min, payload.target_pages_max)
    pages_max = max(payload.target_pages_min, payload.target_pages_max)
    return await run_coursework(
        topic=payload.topic,
        requirements=payload.requirements,
        university_format=payload.university_format,
        target_pages_min=pages_min,
        target_pages_max=pages_max,
    )


@app.get("/")
async def index_page() -> FileResponse:
    return FileResponse("static/index.html")


@app.post("/chat/message", response_model=ChatResponse)
async def chat_message(payload: ChatRequest) -> ChatResponse:
    deps = _build_deps()
    session_id = payload.session_id or str(uuid.uuid4())
    history = list(chat_sessions.get(session_id, []))
    history.append({"role": "user", "text": payload.message})

    context = "\n".join(f"{item['role']}: {item['text']}" for item in history[-8:])
    answer = await deps.llm_client.ask(
        user_prompt=(
            "История диалога:\n"
            f"{context}\n\n"
            f"Последний запрос пользователя: {payload.message}\n"
            "Ответь как академический ассистент по курсовым работам."
        ),
        system_prompt=(
            "Ты AI-ассистент для курсовых работ. "
            "Отвечай структурно, кратко, практично. "
            "Если нужно, давай шаги и checklist."
        ),
    )
    history.append({"role": "assistant", "text": answer})
    chat_sessions[session_id] = history[-30:]
    return ChatResponse(session_id=session_id, answer=answer, history=chat_sessions[session_id])


@app.websocket("/ws/coursework/{session_id}")
async def coursework_ws(websocket: WebSocket, session_id: str) -> None:
    await websocket.accept()
    logger.info("WebSocket connected | session_id=%s", session_id)
    await websocket.send_json({"type": "ws.connected", "session_id": session_id})

    async def send_event(event_type: str, run_id: str | None = None, payload: dict[str, Any] | None = None):
        payload = payload or {}
        logger.info(
            "WS -> client | session_id=%s | run_id=%s | event=%s | payload_keys=%s",
            session_id,
            run_id,
            event_type,
            sorted(payload.keys()),
        )
        await websocket.send_json(
            {
                "type": event_type,
                "session_id": session_id,
                "run_id": run_id,
                "payload": payload,
            }
        )

    try:
        while True:
            message = await websocket.receive_json()
            event_type = message.get("type")
            payload = message.get("payload", {})
            logger.info(
                "WS <- client | session_id=%s | event=%s | payload_keys=%s",
                session_id,
                event_type,
                sorted(payload.keys()),
            )
            if event_type == "run.cancel":
                cancelled = await run_manager.cancel_run(session_id)
                await send_event("run.cancelled" if cancelled else "run.no_active")
                continue

            if event_type == "chat.ask":
                req = ChatRequest(message=payload.get("message", ""), session_id=session_id)
                response = await chat_message(req)
                await send_event("chat.answer", payload={"answer": response.answer, "history": response.history})
                continue

            if event_type != "run.start":
                await send_event("run.unknown_command", payload={"received": event_type})
                continue

            run_id = str(uuid.uuid4())
            topic = payload.get("topic", "").strip()
            requirements = payload.get("requirements", "Академический стиль и обоснованные выводы")
            university_format = payload.get("university_format", "ГОСТ")
            target_pages_min = int(payload.get("target_pages_min", 10))
            target_pages_max = int(payload.get("target_pages_max", 10))
            target_pages_min, target_pages_max = min(target_pages_min, target_pages_max), max(
                target_pages_min, target_pages_max
            )
            if not topic:
                await send_event("run.invalid_payload", run_id=run_id, payload={"error": "topic is required"})
                continue

            async def run_job() -> None:
                async def trace_emitter(event: dict[str, Any]) -> None:
                    sanitized = dict(event)
                    sanitized["run_id"] = run_id
                    if sanitized.get("type") == "trace.state_diff":
                        changes = sanitized.get("payload", {}).get("changes", {})
                        safe = {}
                        for key, value in changes.items():
                            if "token" in key.lower() or "secret" in key.lower():
                                continue
                            safe[key] = value
                        sanitized["payload"] = {"changes": safe}
                    logger.info(
                        "TRACE | session_id=%s | run_id=%s | type=%s | node=%s",
                        session_id,
                        run_id,
                        sanitized.get("type"),
                        sanitized.get("node"),
                    )
                    await websocket.send_json(sanitized)
                    if sanitized.get("type") == "node.finished":
                        quality = sanitized.get("payload", {}).get("quality_score")
                        if quality is not None:
                            await send_event("quality.updated", run_id=run_id, payload={"score": quality})
                        if sanitized.get("node") == "retry_router_node":
                            await send_event("trace.retry", run_id=run_id, payload=sanitized.get("payload", {}))
                        if sanitized.get("node") == "fallback_model_node":
                            await send_event("trace.fallback", run_id=run_id, payload=sanitized.get("payload", {}))
                        if sanitized.get("node") == "recursion_guard_node":
                            await send_event(
                                "trace.recursion_block", run_id=run_id, payload=sanitized.get("payload", {})
                            )

                try:
                    result = await run_coursework(
                        topic,
                        requirements,
                        university_format,
                        target_pages_min=target_pages_min,
                        target_pages_max=target_pages_max,
                        trace_emitter=trace_emitter,
                    )
                    logger.info(
                        "Run completed | session_id=%s | run_id=%s | quality=%s | docx=%s",
                        session_id,
                        run_id,
                        result.get("quality_score"),
                        result.get("output_docx_path"),
                    )
                    await send_event(
                        "run.completed",
                        run_id=run_id,
                        payload={
                            "report": result.get("report", {}),
                            "output_docx_path": result.get("output_docx_path", ""),
                            "pages_estimate": result.get("current_pages_estimate"),
                            "preview_text": (result.get("chapter_text", "") or "")[:20000],
                        },
                    )
                except asyncio.CancelledError:
                    logger.info("Run cancelled | session_id=%s | run_id=%s", session_id, run_id)
                    await send_event("run.cancelled", run_id=run_id)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("Run failed | session_id=%s | run_id=%s", session_id, run_id)
                    await send_event("run.failed", run_id=run_id, payload={"error": str(exc)})
                finally:
                    await run_manager.clear_if_match(session_id, run_id)

            context = await run_manager.start_run(session_id, run_id, run_job)
            if context is None:
                await send_event("run.rejected_active", run_id=run_id, payload={"reason": "single_active_run"})
                continue
            await send_event("run.accepted", run_id=run_id, payload={"policy": "single_active_run"})
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected | session_id=%s", session_id)
        await run_manager.cancel_run(session_id)


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run coursework graph from CLI")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--requirements", default="Академический стиль и обоснованные выводы")
    parser.add_argument("--format", dest="university_format", default="ГОСТ")
    args = parser.parse_args()
    result = asyncio.run(run_coursework(args.topic, args.requirements, args.university_format))
    print(result.get("report", {}))
    print(f"docx: {result.get('output_docx_path', '')}")


if __name__ == "__main__":
    _cli()

