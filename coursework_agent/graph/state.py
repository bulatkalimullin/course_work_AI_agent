"""Graph state contracts for coursework agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, TypedDict


class CourseworkState(TypedDict, total=False):
    topic: str
    requirements: str
    university_format: str
    sections: list[str]
    outline: list[str]
    queries: list[str]
    evidence_pool: list[str]
    filtered_evidence: list[str]
    thesis_draft: str
    chapter_text: str
    citations: list[str]
    fact_check_notes: list[str] 
    style_notes: list[str]
    anti_plagiarism_notes: list[str]
    quality_score: float
    quality_breakdown: dict[str, float]
    quality_history: list[float]
    node_attempts: dict[str, int]
    global_retry_budget: int
    visited_transitions: list[str]
    recursion_blocked: bool
    use_fallback: bool
    report: dict[str, Any]
    output_docx_path: str
    done: bool
    error: str
    current_node: str
    events: list[dict[str, Any]]
    last_transition: str
    run_status: str
    target_pages_min: int
    target_pages_max: int
    target_pages: int
    target_chars: int
    section_word_budgets: dict[str, int]
    section_char_budgets: dict[str, int]
    current_chars: int
    current_pages_estimate: float
    outline_expanded: list[dict[str, Any]]
    section_completion: dict[str, float]
    section_texts: dict[str, str]
    generated_sections: list[str]
    volume_compliance: float
    docx_quality_before: dict[str, Any]
    docx_quality_after: dict[str, Any]
    docx_issues: list[str]
    docx_fixes_applied: list[str]


class TraceEvent(TypedDict, total=False):
    type: str
    session_id: str
    run_id: str
    node: str
    message: str
    payload: dict[str, Any]


@dataclass(slots=True)
class RuntimeConfig:
    max_node_attempts: int = 2
    global_retry_budget: int = 6
    recursion_transition_limit: int = 3
    quality_threshold: float = 0.80
    output_dir: str = "outputs"
    chars_per_page: int = 2000


@dataclass(slots=True)
class RuntimeStats:
    retries_total: int = 0
    fallback_uses: int = 0
    recursion_blocks: int = 0


@dataclass(slots=True)
class RuntimeDeps:
    llm_client: Any
    vector_store: Any
    retry_policy: Any
    quality_evaluator: Any
    docx_exporter: Any
    config: RuntimeConfig = field(default_factory=RuntimeConfig)
    stats: RuntimeStats = field(default_factory=RuntimeStats)
    trace_emitter: Callable[[TraceEvent], Awaitable[None]] | None = None

