from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def docx_format_fix_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "docx_format_fix_node")
    push_transition(state, "docx_quality_audit->docx_format_fix")
    path = state.get("output_docx_path", "")
    if not path:
        state["docx_quality_after"] = {"score_0_100": 0.0, "issues": ["DOCX path is empty."]}
        state["docx_fixes_applied"] = []
        return state

    fixed = deps.docx_exporter.hard_fix_format(path)
    state["docx_fixes_applied"] = list(fixed.get("fixes_applied", []))
    state["docx_quality_after"] = dict(fixed.get("post_audit", {}))
    state["docx_quality_after"]["recolored_runs"] = fixed.get("recolored_runs", 0)
    state["docx_issues"] = list(state["docx_quality_after"].get("issues", []))
    return state

