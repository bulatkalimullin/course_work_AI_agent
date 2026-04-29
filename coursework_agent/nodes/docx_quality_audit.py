from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def docx_quality_audit_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "docx_quality_audit_node")
    push_transition(state, "docx_export->docx_quality_audit")
    path = state.get("output_docx_path", "")
    if not path:
        state["docx_quality_before"] = {"score_0_100": 0.0, "issues": ["DOCX path is empty."]}
        state["docx_issues"] = ["DOCX path is empty."]
        return state

    audit = deps.docx_exporter.audit_format(path)
    state["docx_quality_before"] = audit
    state["docx_issues"] = list(audit.get("issues", []))
    return state

