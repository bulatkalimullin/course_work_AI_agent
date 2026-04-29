from __future__ import annotations

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes.common import bump_attempt, push_transition


async def quality_score_node(state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
    state = bump_attempt(state, "quality_score_node")
    push_transition(state, "anti_plagiarism_hint->quality_score")
    result = deps.quality_evaluator.evaluate(
        requirements=state.get("requirements", ""),
        outline=state.get("outline", []),
        chapter_text=state.get("chapter_text", ""),
        evidence_count=len(state.get("filtered_evidence", [])),
        target_chars=int(state.get("target_chars", 40000)),
        section_completion=state.get("section_completion", {}),
    )
    history = list(state.get("quality_history", []))
    history.append(result.score)
    state["quality_history"] = history
    state["quality_score"] = result.score
    state["quality_breakdown"] = result.breakdown
    state["volume_compliance"] = result.breakdown.get("volume_compliance", 0.0)
    return state

