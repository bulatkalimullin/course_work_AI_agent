from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def recursion_guard_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "recursion_guard_node")
    transition = "retry_router->chapter_writer"
    push_transition(state, transition)
    blocked = deps.retry_policy.recursion_blocked(state, deps, transition)
    state["recursion_blocked"] = blocked
    return state

