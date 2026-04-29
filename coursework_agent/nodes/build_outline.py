from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def build_outline_node(state: CourseworkState, _deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "build_outline_node")
    push_transition(state, "decompose_task->build_outline")
    sections = state.get("sections", [])
    outline = [f"{idx + 1}. {item}" for idx, item in enumerate(sections)]
    target_min = max(int(state.get("target_pages_min", 10)), 5)
    target_max = max(int(state.get("target_pages_max", 50)), target_min)
    if target_min == target_max:
        target_pages = target_min
    else:
        evidence_factor = 0.6 if len(state.get("filtered_evidence", [])) >= 4 else 0.3
        span = target_max - target_min
        target_pages = target_min + int(span * evidence_factor)
    target_chars = target_pages * 2000

    ratios = {
        "Введение": 0.08,
        "Глава 1": 0.25,
        "Глава 2": 0.35,
        "Глава 3": 0.20,
        "Заключение": 0.07,
        "Список использованных источников": 0.03,
        "Приложения": 0.02,
    }
    section_char_budgets: dict[str, int] = {}
    outline_expanded: list[dict[str, object]] = []
    for line in outline:
        ratio = 0.02
        for key, value in ratios.items():
            if key in line:
                ratio = value
                break
        section_char_budgets[line] = int(target_chars * ratio)
        outline_expanded.append(
            {
                "section": line,
                "char_budget": section_char_budgets[line],
                "word_budget": max(section_char_budgets[line] // 6, 120),
            }
        )

    state["outline"] = outline
    state["outline_expanded"] = outline_expanded
    state["target_pages"] = target_pages
    state["target_chars"] = target_chars
    state["current_chars"] = len(state.get("chapter_text", ""))
    state["current_pages_estimate"] = round(state["current_chars"] / 2000, 2)
    state["section_char_budgets"] = section_char_budgets
    state["section_word_budgets"] = {k: max(v // 6, 120) for k, v in section_char_budgets.items()}
    state["section_completion"] = {k: 0.0 for k in section_char_budgets}
    return state

