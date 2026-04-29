from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def final_report_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "final_report_node")
    push_transition(state, "docx_export->final_report")
    state["report"] = {
        "quality_score": state.get("quality_score", 0.0),
        "quality_breakdown": state.get("quality_breakdown", {}),
        "quality_history": state.get("quality_history", []),
        "volume_compliance": state.get("volume_compliance", 0.0),
        "target_pages": state.get("target_pages", 0),
        "current_pages_estimate": state.get("current_pages_estimate", 0.0),
        "retries_total": deps.stats.retries_total,
        "fallback_uses": deps.stats.fallback_uses,
        "recursion_blocks": deps.stats.recursion_blocks,
        "output_docx_path": state.get("output_docx_path", ""),
        "docx_quality_before": state.get("docx_quality_before", {}),
        "docx_quality_after": state.get("docx_quality_after", {}),
        "docx_issues": state.get("docx_issues", []),
        "docx_fixes_applied": state.get("docx_fixes_applied", []),
        "docx_recolored_runs": state.get("docx_quality_after", {}).get("recolored_runs", 0),
    }
    return state

