"""Dependency-free TF-IDF retriever used for retrieval-augmented answers.

Documents are split into sentence chunks, vectorised with TF-IDF and ranked by
cosine similarity. In production this component can be swapped for an
embedding model and a vector store without changing the API layer.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "the",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "you",
    "your",
    "this",
    "that",
    "should",
    "we",
    "our",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_RE.split(text) if s.strip()]


@dataclass
class Chunk:
    doc_id: int
    title: str
    text: str


@dataclass
class Hit:
    chunk: Chunk
    score: float


class TfidfRetriever:
    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        self._vectors: list[dict[str, float]] = []
        self._idf: dict[str, float] = {}

    def fit(self, documents: list[dict]) -> None:
        self.chunks = [
            Chunk(doc["id"], doc["title"], sentence)
            for doc in documents
            for sentence in split_sentences(doc["content"])
        ]
        tokenised = [tokenize(c.title + " " + c.text) for c in self.chunks]
        n = len(tokenised)
        df: Counter[str] = Counter()
        for tokens in tokenised:
            df.update(set(tokens))
        self._idf = {term: math.log((1 + n) / (1 + freq)) + 1 for term, freq in df.items()}
        self._vectors = [self._vectorise(tokens) for tokens in tokenised]

    def _vectorise(self, tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        vec = {t: c * self._idf.get(t, 0.0) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(self, query: str, top_k: int = 3) -> list[Hit]:
        if not self.chunks:
            return []
        q = self._vectorise(tokenize(query))
        scored = [
            Hit(chunk, sum(w * vec.get(t, 0.0) for t, w in q.items()))
            for chunk, vec in zip(self.chunks, self._vectors, strict=True)
        ]
        scored = [h for h in scored if h.score > 0]
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]
