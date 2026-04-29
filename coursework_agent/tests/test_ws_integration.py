from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient

import coursework_agent.app as app_module


def _collect_until(ws, target_type: str, max_messages: int = 20):
    seen = []
    for _ in range(max_messages):
        event = ws.receive_json()
        seen.append(event)
        if event.get("type") == target_type:
            return event, seen
    raise AssertionError(f"Event {target_type} not received. Seen: {seen}")


def test_ws_run_start_and_complete(monkeypatch):
    async def fake_run_coursework(topic: str, requirements: str, university_format: str, trace_emitter=None):
        if trace_emitter:
            await trace_emitter({"type": "node.started", "node": "collect_input_node", "payload": {}})
            await trace_emitter(
                {"type": "node.finished", "node": "collect_input_node", "payload": {"quality_score": 0.91}}
            )
        return {"report": {"quality_score": 0.91}, "output_docx_path": "outputs/fake.docx"}

    monkeypatch.setattr(app_module, "run_coursework", fake_run_coursework)
    client = TestClient(app_module.app)
    with client.websocket_connect("/ws/coursework/test-session-1") as ws:
        ws.send_json(
            {
                "type": "run.start",
                "payload": {
                    "topic": "Kafka architecture",
                    "requirements": "academic style",
                    "university_format": "GOST",
                },
            }
        )
        accepted, _ = _collect_until(ws, "run.accepted")
        assert accepted["type"] == "run.accepted"
        completed, all_events = _collect_until(ws, "run.completed")
        assert completed["payload"]["output_docx_path"] == "outputs/fake.docx"
        assert any(evt.get("type") == "node.started" for evt in all_events)


def test_ws_single_active_run_rejects_second(monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()

    async def fake_run_coursework(topic: str, requirements: str, university_format: str, trace_emitter=None):
        started.set()
        await release.wait()
        return {"report": {"quality_score": 0.5}, "output_docx_path": "outputs/slow.docx"}

    monkeypatch.setattr(app_module, "run_coursework", fake_run_coursework)
    client = TestClient(app_module.app)
    with client.websocket_connect("/ws/coursework/test-session-2") as ws:
        ws.send_json({"type": "run.start", "payload": {"topic": "T1", "requirements": "R1", "university_format": "U"}})
        _collect_until(ws, "run.accepted")
        ws.send_json({"type": "run.start", "payload": {"topic": "T2", "requirements": "R2", "university_format": "U"}})
        rejected, _ = _collect_until(ws, "run.rejected_active")
        assert rejected["payload"]["reason"] == "single_active_run"
        release.set()

