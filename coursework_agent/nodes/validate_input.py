from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def validate_input_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "validate_input_node")
    push_transition(state, "collect_input->validate_input")
    if not state.get("topic", "").strip():
        state["error"] = "Empty topic"
    if not state.get("requirements", "").strip():
        state["requirements"] = "Академический стиль и аргументированная структура."
    return state

