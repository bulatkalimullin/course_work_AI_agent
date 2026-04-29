from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def fallback_model_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "fallback_model_node")
    push_transition(state, "recursion_guard->fallback_model")
    deps.stats.fallback_uses += 1
    state["use_fallback"] = True
    prompt = (
        f"Перепиши и усили текст главы по теме {state.get('topic', '')}. "
        "Сделай текст более аргументированным."
    )
    state["chapter_text"] = await deps.llm_client.ask(
        prompt,
        system_prompt="Ты fallback-модель для улучшения академического текста.",
        use_fallback=True,
    )
    return state

