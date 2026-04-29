from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def evidence_filter_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "evidence_filter_node")
    push_transition(state, "retrieve_sources->evidence_filter")
    evidence = state.get("evidence_pool", [])
    deduped: list[str] = []
    for item in evidence:
        if item not in deduped:
            deduped.append(item)
    state["filtered_evidence"] = deduped[:6]
    return state

