"""Answer generation.

The default ``ExtractiveGenerator`` builds a grounded answer from the retrieved
chunks, so the service runs offline with no API keys or cost. The ``Generator``
protocol is the seam where a hosted LLM (for example Amazon Bedrock) can be
plugged in.
"""

from typing import Protocol

from app.retriever import Hit

MIN_CONFIDENCE = 0.1


class Generator(Protocol):
    name: str

    def generate(self, question: str, hits: list[Hit]) -> str: ...


class ExtractiveGenerator:
    name = "extractive-local"

    def generate(self, question: str, hits: list[Hit]) -> str:
        if not hits or hits[0].score < MIN_CONFIDENCE:
            return "I could not find an answer to that in the knowledge base."
        return " ".join(h.chunk.text for h in hits)
