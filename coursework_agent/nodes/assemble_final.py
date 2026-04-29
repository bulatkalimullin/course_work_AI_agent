from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def assemble_final_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "assemble_final_node")
    push_transition(state, "retry_router->assemble_final")
    if not state.get("chapter_text", "").strip():
        state["error"] = "No chapter text produced"
    return state

