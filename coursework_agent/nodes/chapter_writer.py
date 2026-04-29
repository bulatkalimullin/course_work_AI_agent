from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def chapter_writer_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "chapter_writer_node")
    push_transition(state, "thesis_draft->chapter_writer")
    evidence = "\n".join(f"- {item}" for item in state.get("filtered_evidence", []))
    section_texts = dict(state.get("section_texts", {}))
    section_completion = dict(state.get("section_completion", {}))
    section_budgets = dict(state.get("section_char_budgets", {}))
    target_chars = int(state.get("target_chars", 40000))

    for section in state.get("outline", []):
        budget = max(section_budgets.get(section, 1200), 800)
        current_text = section_texts.get(section, "")
        remaining = budget - len(current_text)
        if remaining <= 0:
            section_completion[section] = 1.0
            continue

        # Generate section in chunks to approach large target volume safely.
        chunks_to_generate = 2 if remaining > 3000 else 1
        parts: list[str] = [current_text] if current_text else []
        for _ in range(chunks_to_generate):
            partial = await deps.llm_client.ask(
                (
                    f"Тема: {state.get('topic', '')}\n"
                    f"Раздел: {section}\n"
                    f"Требуемый объём символов для раздела: {budget}\n"
                    f"Уже написано: {len(''.join(parts))}\n"
                    f"Тезисы:\n{state.get('thesis_draft', '')}\n"
                    f"Материалы:\n{evidence}\n"
                    "Продолжи раздел в академическом стиле, с подзаголовками и аргументацией."
                ),
                system_prompt="Ты автор большой курсовой работы по ГОСТ. Пиши подробно и структурно.",
                use_fallback=state.get("use_fallback", False),
                max_tokens=1600,
            )
            if partial.strip():
                parts.append(partial.strip())
            if len("\n\n".join(parts)) >= budget:
                break
        final_section = "\n\n".join(parts).strip()
        section_texts[section] = final_section
        section_completion[section] = round(min(len(final_section) / float(budget), 1.0), 3)

    merged = []
    for section in state.get("outline", []):
        text = section_texts.get(section, "")
        merged.append(f"{section}\n{text}".strip())
    chapter_text = "\n\n".join(merged)
    if len(chapter_text) < target_chars:
        expansion = await deps.llm_client.ask(
            (
                f"Текущий текст длиной {len(chapter_text)} символов. "
                f"Нужно приблизиться к {target_chars} символам.\n"
                "Расширь аналитические и практические разделы, не меняя структуру."
            ),
            system_prompt="Ты редактор-расширитель академического текста. Добавляй релевантную глубину.",
            use_fallback=state.get("use_fallback", False),
            max_tokens=1800,
        )
        chapter_text = f"{chapter_text}\n\n{expansion}".strip()

    state["section_texts"] = section_texts
    state["section_completion"] = section_completion
    state["generated_sections"] = [section for section, progress in section_completion.items() if progress >= 0.95]
    state["chapter_text"] = chapter_text
    state["current_chars"] = len(chapter_text)
    state["current_pages_estimate"] = round(state["current_chars"] / deps.config.chars_per_page, 2)
    if deps.trace_emitter:
        await deps.trace_emitter(
            {
                "type": "trace.volume_progress",
                "node": "chapter_writer_node",
                "payload": {
                    "current_chars": state["current_chars"],
                    "target_chars": target_chars,
                    "current_pages_estimate": state["current_pages_estimate"],
                    "target_pages": state.get("target_pages"),
                },
            }
        )
    return state

