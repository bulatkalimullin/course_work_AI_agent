from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def query_generation_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "query_generation_node")
    push_transition(state, "build_outline->query_generation")
    topic = state.get("topic", "")
    outline = state.get("outline", [])
    queries = [f"{topic} {line}" for line in outline]
    state["queries"] = queries
    return state

