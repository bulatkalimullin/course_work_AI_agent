from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def style_normalizer_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "style_normalizer_node")
    push_transition(state, "fact_check->style_normalizer")
    prompt = (
        "Приведи текст к академическому стилю, сохрани смысл и структуру.\n\n"
        f"{state.get('chapter_text', '')}"
    )
    chapter = await deps.llm_client.ask(
        prompt,
        system_prompt="Ты редактор научных текстов.",
        use_fallback=state.get("use_fallback", False),
    )
    state["chapter_text"] = chapter
    state["style_notes"] = ["Стиль приведен к академическому."]
    return state

