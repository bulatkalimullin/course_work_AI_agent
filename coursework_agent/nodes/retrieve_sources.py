from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def retrieve_sources_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "retrieve_sources_node")
    push_transition(state, "query_generation->retrieve_sources")
    queries = state.get("queries", [])
    deps.vector_store.clear()
    synthetic_sources = [f"Источник: {query}. Ключевые идеи и аргументы." for query in queries]
    deps.vector_store.add_many(synthetic_sources)
    state["evidence_pool"] = deps.vector_store.query(state.get("topic", ""), top_k=8)
    return state

