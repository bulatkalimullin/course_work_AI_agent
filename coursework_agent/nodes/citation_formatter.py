from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def citation_formatter_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "citation_formatter_node")
    push_transition(state, "chapter_writer->citation_formatter")
    evidence = state.get("filtered_evidence", [])
    state["citations"] = [f"[{idx}] {item}" for idx, item in enumerate(evidence, start=1)]
    return state

