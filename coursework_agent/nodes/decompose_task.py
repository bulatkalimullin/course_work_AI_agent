from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def decompose_task_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "decompose_task_node")
    push_transition(state, "validate_input->decompose_task")
    topic = state.get("topic", "Тема")
    state["sections"] = [
        "Титульный лист",
        "Содержание",
        f"Введение: актуальность темы '{topic}'",
        "Глава 1. Теоретические основы исследования",
        "Глава 2. Аналитическая часть и обзор решений",
        "Глава 3. Проектные рекомендации и практическая реализация",
        "Заключение",
        "Список использованных источников",
        "Приложения",
    ]
    return state

