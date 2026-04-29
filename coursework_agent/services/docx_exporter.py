"""Word document exporter."""

from __future__ import annotations

import os
from datetime import UTC, datetime

from docx import Document


class DocxExporter:
    def export(
        self,
        *,
        topic: str,
        outline: list[str],
        chapter_text: str,
        citations: list[str],
        output_dir: str,
        section_texts: dict[str, str] | None = None,
    ) -> dict[str, object]:
        os.makedirs(output_dir, exist_ok=True)
        ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(ch if ch.isalnum() else "_" for ch in topic)[:40] or "coursework"
        path = os.path.join(output_dir, f"{safe_name}_{ts}.docx")

        document = Document()
        document.add_heading(topic, level=1)
        document.add_heading("Содержание", level=2)
        for item in outline:
            document.add_paragraph(item, style="List Bullet")
        blocks = section_texts or {"Основной текст": chapter_text}
        for section, text in blocks.items():
            document.add_heading(section, level=2)
            document.add_paragraph(text or "")
        if citations:
            document.add_heading("Список литературы", level=2)
            for citation in citations:
                document.add_paragraph(citation, style="List Number")
        document.save(path)
        total_chars = sum(len(text or "") for text in blocks.values())
        pages_estimate = round(total_chars / 2000, 2)
        return {"path": path, "pages_estimate": pages_estimate, "total_chars": total_chars}

