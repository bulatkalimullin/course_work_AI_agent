"""LangGraph builder for coursework workflow."""

from __future__ import annotations

import logging
from typing import Any

from langgraph.graph import END, START, StateGraph

from coursework_agent.graph.state import CourseworkState, RuntimeDeps
from coursework_agent.nodes import (
    anti_plagiarism_hint_node,
    assemble_final_node,
    build_outline_node,
    chapter_writer_node,
    citation_formatter_node,
    collect_input_node,
    decompose_task_node,
    docx_format_fix_node,
    docx_export_node,
    docx_quality_audit_node,
    evidence_filter_node,
    fact_check_node,
    fallback_model_node,
    final_report_node,
    query_generation_node,
    quality_score_node,
    recursion_guard_node,
    retry_router_node,
    retrieve_sources_node,
    style_normalizer_node,
    thesis_draft_node,
    validate_input_node,
)

logger = logging.getLogger("coursework_agent.graph")


def _route_after_retry(state: CourseworkState) -> str:
    if state.get("done", False):
        return "assemble_final"
    return "recursion_guard"


def _route_after_guard(state: CourseworkState) -> str:
    if state.get("recursion_blocked", False) or state.get("use_fallback", False):
        return "fallback_model"
    return "chapter_writer"


def _state_diff(before: CourseworkState, after: CourseworkState) -> dict[str, Any]:
    changed: dict[str, Any] = {}
    keys = set(before.keys()) | set(after.keys())
    for key in keys:
        if before.get(key) != after.get(key):
            value = after.get(key)
            if isinstance(value, str) and len(value) > 300:
                changed[key] = f"{value[:300]}...<truncated>"
            elif isinstance(value, list) and len(value) > 20:
                changed[key] = value[:20] + ["<truncated>"]
            else:
                changed[key] = value
    return changed


def build_graph(deps: RuntimeDeps):
    def bind(node_fn):
        async def _wrapped(state: CourseworkState) -> CourseworkState:
            node_name = node_fn.__name__
            before = dict(state)
            state["current_node"] = node_name
            logger.info(
                "Node start | node=%s | topic=%s | retries_left=%s",
                node_name,
                state.get("topic", ""),
                state.get("global_retry_budget"),
            )
            if deps.trace_emitter:
                await deps.trace_emitter({"type": "node.started", "node": node_name, "payload": {}})
            try:
                updated = await node_fn(state, deps)
                logger.info(
                    "Node finish | node=%s | quality=%s | use_fallback=%s | recursion_blocked=%s",
                    node_name,
                    updated.get("quality_score"),
                    updated.get("use_fallback"),
                    updated.get("recursion_blocked"),
                )
                if deps.trace_emitter:
                    await deps.trace_emitter(
                        {
                            "type": "trace.state_diff",
                            "node": node_name,
                            "payload": {"changes": _state_diff(before, updated)},
                        }
                    )
                    await deps.trace_emitter(
                        {
                            "type": "node.finished",
                            "node": node_name,
                            "payload": {
                                "quality_score": updated.get("quality_score"),
                                "run_status": updated.get("run_status", "running"),
                            },
                        }
                    )
                return updated
            except Exception as exc:
                logger.exception("Node error | node=%s | error=%s", node_name, exc)
                if deps.trace_emitter:
                    await deps.trace_emitter(
                        {"type": "node.error", "node": node_name, "payload": {"error": str(exc)}}
                    )
                raise

        return _wrapped

    graph = StateGraph(CourseworkState)
    graph.add_node("collect_input", bind(collect_input_node))
    graph.add_node("validate_input", bind(validate_input_node))
    graph.add_node("decompose_task", bind(decompose_task_node))
    graph.add_node("build_outline", bind(build_outline_node))
    graph.add_node("query_generation", bind(query_generation_node))
    graph.add_node("retrieve_sources", bind(retrieve_sources_node))
    graph.add_node("evidence_filter", bind(evidence_filter_node))
    graph.add_node("thesis_draft", bind(thesis_draft_node))
    graph.add_node("chapter_writer", bind(chapter_writer_node))
    graph.add_node("citation_formatter", bind(citation_formatter_node))
    graph.add_node("fact_check", bind(fact_check_node))
    graph.add_node("style_normalizer", bind(style_normalizer_node))
    graph.add_node("anti_plagiarism_hint", bind(anti_plagiarism_hint_node))
    graph.add_node("quality_score", bind(quality_score_node))
    graph.add_node("retry_router", bind(retry_router_node))
    graph.add_node("recursion_guard", bind(recursion_guard_node))
    graph.add_node("fallback_model", bind(fallback_model_node))
    graph.add_node("assemble_final", bind(assemble_final_node))
    graph.add_node("docx_export", bind(docx_export_node))
    graph.add_node("docx_quality_audit", bind(docx_quality_audit_node))
    graph.add_node("docx_format_fix", bind(docx_format_fix_node))
    graph.add_node("final_report", bind(final_report_node))

    graph.add_edge(START, "collect_input")
    graph.add_edge("collect_input", "validate_input")
    graph.add_edge("validate_input", "decompose_task")
    graph.add_edge("decompose_task", "build_outline")
    graph.add_edge("build_outline", "query_generation")
    graph.add_edge("query_generation", "retrieve_sources")
    graph.add_edge("retrieve_sources", "evidence_filter")
    graph.add_edge("evidence_filter", "thesis_draft")
    graph.add_edge("thesis_draft", "chapter_writer")
    graph.add_edge("chapter_writer", "citation_formatter")
    graph.add_edge("citation_formatter", "fact_check")
    graph.add_edge("fact_check", "style_normalizer")
    graph.add_edge("style_normalizer", "anti_plagiarism_hint")
    graph.add_edge("anti_plagiarism_hint", "quality_score")
    graph.add_edge("quality_score", "retry_router")
    graph.add_conditional_edges(
        "retry_router",
        _route_after_retry,
        {"assemble_final": "assemble_final", "recursion_guard": "recursion_guard"},
    )
    graph.add_conditional_edges(
        "recursion_guard",
        _route_after_guard,
        {"chapter_writer": "chapter_writer", "fallback_model": "fallback_model"},
    )
    graph.add_edge("fallback_model", "quality_score")
    graph.add_edge("assemble_final", "docx_export")
    graph.add_edge("docx_export", "docx_quality_audit")
    graph.add_edge("docx_quality_audit", "docx_format_fix")
    graph.add_edge("docx_format_fix", "final_report")
    graph.add_edge("final_report", END)

    return graph.compile()

