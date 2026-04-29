"""Simple in-memory vector store with cosine retrieval."""

from __future__ import annotations

import math
from dataclasses import dataclass


def _tokenize(text: str) -> list[str]:
    normalized = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return [token for token in normalized.split() if token]


def _term_frequency(tokens: list[str]) -> dict[str, float]:
    tf: dict[str, float] = {}
    if not tokens:
        return tf
    for token in tokens:
        tf[token] = tf.get(token, 0.0) + 1.0
    length = float(len(tokens))
    return {k: v / length for k, v in tf.items()}


def _cosine_dict(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    numerator = sum(left[k] * right.get(k, 0.0) for k in left)
    left_norm = math.sqrt(sum(v * v for v in left.values()))
    right_norm = math.sqrt(sum(v * v for v in right.values()))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return numerator / (left_norm * right_norm)


@dataclass(slots=True)
class VectorRecord:
    text: str
    vector: dict[str, float]


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._records: list[VectorRecord] = []

    def add_many(self, chunks: list[str]) -> None:
        for chunk in chunks:
            tokens = _tokenize(chunk)
            self._records.append(VectorRecord(text=chunk, vector=_term_frequency(tokens)))

    def clear(self) -> None:
        self._records.clear()

    def query(self, text: str, top_k: int = 6) -> list[str]:
        query_vector = _term_frequency(_tokenize(text))
        scored = [(record.text, _cosine_dict(query_vector, record.vector)) for record in self._records]
        scored.sort(key=lambda item: item[1], reverse=True)
        return [txt for txt, _ in scored[:top_k] if txt]

