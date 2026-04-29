from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def docx_export_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "docx_export_node")
    push_transition(state, "assemble_final->docx_export")
    export_result = deps.docx_exporter.export(
        topic=state.get("topic", "Курсовая"),
        outline=state.get("outline", []),
        chapter_text=state.get("chapter_text", ""),
        citations=state.get("citations", []),
        output_dir=deps.config.output_dir,
        section_texts=state.get("section_texts", {}),
    )
    state["output_docx_path"] = str(export_result.get("path", ""))
    state["current_pages_estimate"] = float(export_result.get("pages_estimate", state.get("current_pages_estimate", 0.0)))
    state["current_chars"] = int(export_result.get("total_chars", state.get("current_chars", 0)))
    return state

