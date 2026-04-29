from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def fact_check_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "fact_check_node")
    push_transition(state, "citation_formatter->fact_check")
    notes: list[str] = []
    if len(state.get("filtered_evidence", [])) < 3:
        notes.append("Недостаточно источников для надежной аргументации.")
    if "TODO" in state.get("chapter_text", ""):
        notes.append("В тексте остались незаполненные маркеры TODO.")
    state["fact_check_notes"] = notes or ["Проверка пройдена."]
    return state

