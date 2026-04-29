from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def retry_router_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "retry_router_node")
    push_transition(state, "quality_score->retry_router")
    score = state.get("quality_score", 0.0)
    enough_volume = state.get("volume_compliance", 0.0) >= 0.9
    if score >= deps.config.quality_threshold and enough_volume:
        state["done"] = True
        return state

    can_retry = deps.retry_policy.can_retry_node(state, deps, "chapter_writer_node")
    if can_retry:
        deps.retry_policy.consume_retry(state, deps)
        state["done"] = False
        state["use_fallback"] = False
        return state

    if state.get("use_fallback", False):
        # Stop infinite fallback loops if quality/volume still below target.
        state["done"] = True
        return state

    state["use_fallback"] = True
    state["done"] = False
    return state

