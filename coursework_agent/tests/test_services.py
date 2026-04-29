from __future__ import annotations

from docx import Document
from docx.enum.dml import MSO_THEME_COLOR_INDEX
from docx.shared import RGBColor

from coursework_agent.services.docx_exporter import DocxExporter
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


def test_docx_audit_and_hard_fix(tmp_path):
    source = tmp_path / "bad.docx"
    doc = Document()
    p = doc.add_paragraph("Тестовый абзац")
    p.runs[0].font.name = "Arial"
    p.runs[0].font.color.theme_color = MSO_THEME_COLOR_INDEX.ACCENT_1
    doc.save(source)

    exporter = DocxExporter()
    before = exporter.audit_format(str(source))
    assert before["score_0_100"] < 100
    assert before["checks"]["text_color"]["violations_count"] > 0
    fixed = exporter.hard_fix_format(str(source))
    assert fixed["fixes_applied"]
    assert fixed["recolored_runs"] > 0
    after = fixed["post_audit"]
    assert after["score_0_100"] >= before["score_0_100"]
    assert after["checks"]["text_color"]["violations_count"] == 0

    fixed_doc = Document(source)
    for par in fixed_doc.paragraphs:
        for run in par.runs:
            if not (run.text or "").strip():
                continue
            assert run.font.color is not None
            assert run.font.color.theme_color is None
            assert run.font.color.rgb in (None, RGBColor(0, 0, 0))

