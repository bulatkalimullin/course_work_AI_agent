from __future__ import annotations

from coursework_agent.services.quality_eval import QualityEvaluator
from coursework_agent.services.vector_store import InMemoryVectorStore


def test_vector_store_query_returns_ranked_chunks():
    store = InMemoryVectorStore()
    store.add_many(
        [
            "Kafka используется для потоковой передачи событий.",
            "PostgreSQL хранит транзакционные данные.",
            "NATS удобен для легковесных брокерных сообщений.",
        ]
    )
    result = store.query("событий потоковой передачи", top_k=2)
    assert result
    assert "Kafka" in result[0]


def test_quality_evaluator_returns_breakdown():
    evaluator = QualityEvaluator()
    quality = evaluator.evaluate(
        requirements="Нужен академический текст",
        outline=["1. Введение", "2. Анализ", "3. Выводы"],
        chapter_text="Согласно источникам, проведен анализ и сформулированы выводы." * 60,
        evidence_count=5,
        target_chars=4000,
        section_completion={"1. Введение": 1.0, "2. Анализ": 0.8, "3. Выводы": 0.9},
    )
    assert quality.score > 0
    assert set(quality.breakdown) == {
        "completeness",
        "structure_compliance",
        "factual_alignment",
        "style_academic",
        "volume_compliance",
        "section_coverage",
    }

