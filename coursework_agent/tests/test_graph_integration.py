from __future__ import annotations

import asyncio

from coursework_agent.graph import RuntimeConfig, RuntimeDeps, build_graph
from coursework_agent.services.docx_exporter import DocxExporter
from coursework_agent.services.quality_eval import QualityEvaluator
from coursework_agent.services.retry_policy import RetryPolicy
from coursework_agent.services.vector_store import InMemoryVectorStore


class FakeLLMClient:
    async def ask(self, user_prompt: str, **kwargs) -> str:
        if "Сформулируй 4-6 тезисов" in user_prompt:
            return "1) Актуальность темы.\n2) Теоретическая база.\n3) Практическая ценность."
        if "академическому стилю" in user_prompt:
            return "Согласно источникам, тема имеет практическую значимость и требует системного анализа."
        return (
            "Согласно источникам, исследуемая тема демонстрирует прикладную ценность. "
            "Анализ подтверждает необходимость структурного подхода и обоснованных выводов."
        )


def test_graph_end_to_end_generates_docx(tmp_path):
    deps = RuntimeDeps(
        llm_client=FakeLLMClient(),
        vector_store=InMemoryVectorStore(),
        retry_policy=RetryPolicy(),
        quality_evaluator=QualityEvaluator(),
        docx_exporter=DocxExporter(),
        config=RuntimeConfig(output_dir=str(tmp_path), quality_threshold=0.3),
    )
    graph = build_graph(deps)
    result = asyncio.run(
        graph.ainvoke(
            {
                "topic": "Анализ систем очередей",
                "requirements": "Академический стиль, структура, источники",
                "university_format": "ГОСТ",
                "global_retry_budget": deps.config.global_retry_budget,
                "node_attempts": {},
                "visited_transitions": [],
            }
        )
    )
    assert result["report"]["quality_score"] >= 0.3
    assert result["output_docx_path"]

