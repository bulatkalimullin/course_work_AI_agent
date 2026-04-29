from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def anti_plagiarism_hint_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "anti_plagiarism_hint_node")
    push_transition(state, "style_normalizer->anti_plagiarism_hint")
    notes = ["Проверить цитаты и перефразировать чрезмерно шаблонные фрагменты."]
    state["anti_plagiarism_notes"] = notes
    return state

