from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def thesis_draft_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "thesis_draft_node")
    push_transition(state, "evidence_filter->thesis_draft")
    prompt = (
        f"Тема: {state.get('topic', '')}\n"
        f"Требования: {state.get('requirements', '')}\n"
        "Сформулируй 4-6 тезисов для курсовой."
    )
    state["thesis_draft"] = await deps.llm_client.ask(
        prompt,
        system_prompt="Ты научный ассистент. Пиши академично и структурно.",
        use_fallback=state.get("use_fallback", False),
    )
    return state

