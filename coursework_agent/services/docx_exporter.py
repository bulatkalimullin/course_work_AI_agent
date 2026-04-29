"""Word document exporter."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Mm, Pt, RGBColor


class DocxExporter:
    @staticmethod
    def _strip_markdown_line(line: str) -> str:
        text = line.strip()
        if not text:
            return ""
        text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text)  # headings
        text = re.sub(r"^\s*[-*+]\s+", "", text)  # unordered lists
        text = re.sub(r"^\s*\d+[.)]\s+", "", text)  # ordered lists
        text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)  # bold
        text = re.sub(r"\*(.*?)\*", r"\1", text)  # italic
        text = re.sub(r"`([^`]*)`", r"\1", text)  # inline code
        return text.strip()

    @classmethod
    def _deserialize_markdown(cls, text: str) -> list[str]:
        normalized = (text or "").replace("\r\n", "\n").strip()
        if not normalized:
            return []
        paragraphs: list[str] = []
        buffer: list[str] = []
        for raw in normalized.split("\n"):
            line = cls._strip_markdown_line(raw)
            if not line:
                if buffer:
                    paragraphs.append(" ".join(buffer).strip())
                    buffer.clear()
                continue
            buffer.append(line)
        if buffer:
            paragraphs.append(" ".join(buffer).strip())
        return [p for p in paragraphs if p]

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
            for paragraph in self._deserialize_markdown(text or ""):
                document.add_paragraph(paragraph)
        if citations:
            document.add_heading("Список литературы", level=2)
            for citation in citations:
                clean = self._strip_markdown_line(citation)
                document.add_paragraph(clean or citation, style="List Number")
        document.save(path)
        total_chars = sum(len(text or "") for text in blocks.values())
        pages_estimate = round(total_chars / 2000, 2)
        return {"path": path, "pages_estimate": pages_estimate, "total_chars": total_chars}

    def audit_format(self, path: str) -> dict[str, object]:
        document = Document(path)
        issues: list[str] = []
        recommendations: list[str] = []
        checks: dict[str, dict[str, int]] = {
            "margins": {"ok_count": 0, "violations_count": 0},
            "font": {"ok_count": 0, "violations_count": 0},
            "line_spacing": {"ok_count": 0, "violations_count": 0},
            "first_line_indent": {"ok_count": 0, "violations_count": 0},
            "alignment": {"ok_count": 0, "violations_count": 0},
            "text_color": {"ok_count": 0, "violations_count": 0},
        }

        for section in document.sections:
            left_ok = abs(float(section.left_margin.mm) - 30.0) <= 1.0
            right_ok = abs(float(section.right_margin.mm) - 10.0) <= 1.0
            top_ok = abs(float(section.top_margin.mm) - 20.0) <= 1.0
            bottom_ok = abs(float(section.bottom_margin.mm) - 20.0) <= 1.0
            if left_ok and right_ok and top_ok and bottom_ok:
                checks["margins"]["ok_count"] += 1
            else:
                checks["margins"]["violations_count"] += 1
                issues.append("Поля страницы не соответствуют ГОСТ 7.32-2017 (30/10/20/20 мм).")

        for paragraph in document.paragraphs:
            text = (paragraph.text or "").strip()
            if not text:
                continue
            pf = paragraph.paragraph_format
            line_ok = pf.line_spacing is not None and abs(float(pf.line_spacing) - 1.5) <= 0.05
            indent_ok = (
                pf.first_line_indent is not None and abs(float(pf.first_line_indent.cm) - 1.25) <= 0.1
            )
            align_ok = paragraph.alignment in (WD_ALIGN_PARAGRAPH.JUSTIFY, None)

            if line_ok:
                checks["line_spacing"]["ok_count"] += 1
            else:
                checks["line_spacing"]["violations_count"] += 1
            if indent_ok:
                checks["first_line_indent"]["ok_count"] += 1
            else:
                checks["first_line_indent"]["violations_count"] += 1
            if align_ok:
                checks["alignment"]["ok_count"] += 1
            else:
                checks["alignment"]["violations_count"] += 1

            for run in paragraph.runs:
                run_text = (run.text or "").strip()
                if not run_text:
                    continue
                font_name = (run.font.name or "").strip()
                size_pt = float(run.font.size.pt) if run.font.size else 0.0
                if font_name == "Times New Roman" and abs(size_pt - 14.0) <= 0.2:
                    checks["font"]["ok_count"] += 1
                else:
                    checks["font"]["violations_count"] += 1

                color = run.font.color
                rgb = color.rgb if color else None
                theme = color.theme_color if color else None
                color_ok = (rgb is None and theme is None) or (str(rgb) == "000000" and theme is None)
                if color_ok:
                    checks["text_color"]["ok_count"] += 1
                else:
                    checks["text_color"]["violations_count"] += 1

        if checks["font"]["violations_count"] > 0:
            issues.append("Шрифт/кегль должны быть Times New Roman, 14 pt.")
        if checks["line_spacing"]["violations_count"] > 0:
            issues.append("Межстрочный интервал должен быть 1.5.")
        if checks["first_line_indent"]["violations_count"] > 0:
            issues.append("Абзацный отступ должен быть 1.25 см.")
        if checks["alignment"]["violations_count"] > 0:
            issues.append("Основной текст должен быть выровнен по ширине.")
        if checks["text_color"]["violations_count"] > 0:
            issues.append("Цвет основного текста должен быть черный (без theme color).")

        weights = {
            "margins": 25,
            "font": 25,
            "line_spacing": 20,
            "first_line_indent": 15,
            "alignment": 15,
            "text_color": 10,
        }
        score = 0.0
        for key, weight in weights.items():
            total = checks[key]["ok_count"] + checks[key]["violations_count"]
            ratio = checks[key]["ok_count"] / total if total else 1.0
            score += ratio * weight
        score_0_100 = round(score, 2)

        if issues:
            recommendations.append("Применить hard-autofix форматирования по ГОСТ.")
        return {
            "score_0_100": score_0_100,
            "checks": checks,
            "issues": issues,
            "recommendations": recommendations,
        }

    def hard_fix_format(self, path: str) -> dict[str, object]:
        document = Document(path)
        fixes_applied: list[str] = []

        for section in document.sections:
            section.left_margin = Mm(30)
            section.right_margin = Mm(10)
            section.top_margin = Mm(20)
            section.bottom_margin = Mm(20)
        fixes_applied.append("Поля страницы выставлены: левое 30мм, правое 10мм, верх/низ 20мм.")

        normal_style = document.styles["Normal"]
        normal_style.font.name = "Times New Roman"
        normal_style.font.size = Pt(14)
        normal_style.font.color.rgb = RGBColor(0, 0, 0)
        pf = normal_style.paragraph_format
        pf.line_spacing = 1.5
        pf.first_line_indent = Cm(1.25)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        fixes_applied.append("Style Normal обновлен: TNR 14, 1.5 интервал, отступ 1.25см, выравнивание по ширине.")

        recolored_runs = 0
        for paragraph in document.paragraphs:
            if not (paragraph.text or "").strip():
                continue
            cleaned_paragraphs = self._deserialize_markdown(paragraph.text)
            if cleaned_paragraphs:
                paragraph.text = cleaned_paragraphs[0]
            else:
                paragraph.text = self._strip_markdown_line(paragraph.text)
            pformat = paragraph.paragraph_format
            pformat.line_spacing = 1.5
            pformat.first_line_indent = Cm(1.25)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            for run in paragraph.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(14)
                run.font.color.rgb = RGBColor(0, 0, 0)
                if run.font.color is not None:
                    run.font.color.theme_color = None
                recolored_runs += 1
        fixes_applied.append("Все абзацы и run приведены к ГОСТ-параметрам.")
        fixes_applied.append(f"Принудительно установлен черный цвет текста: {recolored_runs} run.")

        document.save(path)
        post_audit = self.audit_format(path)
        return {
            "path": path,
            "fixes_applied": fixes_applied,
            "recolored_runs": recolored_runs,
            "post_audit": post_audit,
        }

