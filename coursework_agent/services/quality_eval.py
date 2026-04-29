"""Quality scoring service."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class QualityResult:
    score: float
    breakdown: dict[str, float]
    verdict: str


class QualityEvaluator:
    def evaluate(
        self,
        *,
        requirements: str,
        outline: list[str],
        chapter_text: str,
        evidence_count: int,
        target_chars: int,
        section_completion: dict[str, float] | None = None,
    ) -> QualityResult:
        completeness = min(len(chapter_text) / 3000.0, 1.0)
        structure_compliance = 1.0 if outline and all(item.strip() for item in outline) else 0.4
        factual_alignment = min(evidence_count / 6.0, 1.0)
        style_academic = 0.9 if "источник" in chapter_text.lower() or "согласно" in chapter_text.lower() else 0.6
        if not requirements.strip():
            completeness *= 0.7

        volume_compliance = min(len(chapter_text) / max(target_chars, 1), 1.0)
        section_completion = section_completion or {}
        section_coverage = (
            sum(section_completion.values()) / len(section_completion)
            if section_completion
            else structure_compliance
        )
        score = (
            completeness
            + structure_compliance
            + factual_alignment
            + style_academic
            + volume_compliance
            + section_coverage
        ) / 6.0
        verdict = "pass" if score >= 0.8 else "needs_retry"
        return QualityResult(
            score=score,
            breakdown={
                "completeness": completeness,
                "structure_compliance": structure_compliance,
                "factual_alignment": factual_alignment,
                "style_academic": style_academic,
                "volume_compliance": volume_compliance,
                "section_coverage": section_coverage,
            },
            verdict=verdict,
        )

