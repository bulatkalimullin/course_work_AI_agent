from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def collect_input_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "collect_input_node")
    push_transition(state, "start->collect_input")
    state.setdefault("topic", "Курсовая работа")
    state.setdefault("requirements", "Академический стиль, структура, список источников")
    state.setdefault("university_format", "ГОСТ")
    state.setdefault("quality_history", [])
    state.setdefault("node_attempts", {})
    return state

