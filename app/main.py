"""FastAPI service: a small retrieval-augmented knowledge API."""

import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from app.config import settings
from app.db import Database
from app.guardrails import MAX_QUESTION_CHARS, redact_pii
from app.llm import ExtractiveGenerator
from app.retriever import TfidfRetriever

logging.basicConfig(level=logging.INFO, format='{"level":"%(levelname)s","msg":"%(message)s"}')
logger = logging.getLogger("knowledge-api")

DEMO_DATA = Path(__file__).resolve().parent.parent / "data" / "sample_docs.json"


class DocumentIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20_000)
    tags: list[str] = Field(default_factory=list)


class Document(DocumentIn):
    id: int
    created_at: str


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=MAX_QUESTION_CHARS)
    top_k: int | None = Field(default=None, ge=1, le=10)


class Source(BaseModel):
    doc_id: int
    title: str
    snippet: str
    score: float


class Answer(BaseModel):
    answer: str
    sources: list[Source]
    model: str
    latency_ms: float


class State:
    db: Database
    retriever: TfidfRetriever
    generator = ExtractiveGenerator()

    def reindex(self) -> None:
        self.retriever.fit(self.db.list_documents())


state = State()


def create_app(db_path: str | None = None, seed: bool | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        state.db = Database(db_path or settings.db_path)
        state.retriever = TfidfRetriever()
        do_seed = settings.seed_demo_data if seed is None else seed
        if do_seed and state.db.count_documents() == 0:
            for doc in json.loads(DEMO_DATA.read_text(encoding="utf-8")):
                state.db.add_document(doc["title"], doc["content"], doc.get("tags", []))
            logger.info("seeded demo knowledge base")
        state.reindex()
        yield

    app = FastAPI(
        title="Cloud AI Knowledge API",
        version="1.0.0",
        description="Retrieval-augmented Q&A over an internal knowledge base.",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["ops"])
    def health() -> dict:
        return {"status": "ok", "documents": state.db.count_documents()}

    @app.get("/metrics", tags=["ops"])
    def metrics() -> dict:
        return {
            "documents_total": state.db.count_documents(),
            "chunks_indexed": len(state.retriever.chunks),
            **state.db.query_stats(),
        }

    @app.get("/documents", response_model=list[Document], tags=["documents"])
    def list_documents() -> list[dict]:
        return state.db.list_documents()

    @app.get("/documents/{doc_id}", response_model=Document, tags=["documents"])
    def get_document(doc_id: int) -> dict:
        doc = state.db.get_document(doc_id)
        if doc is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found")
        return doc

    @app.post(
        "/documents",
        response_model=Document,
        status_code=status.HTTP_201_CREATED,
        tags=["documents"],
    )
    def add_document(doc: DocumentIn) -> dict:
        doc_id = state.db.add_document(doc.title, doc.content, doc.tags)
        state.reindex()
        logger.info("document added id=%s", doc_id)
        return state.db.get_document(doc_id)

    @app.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["documents"])
    def delete_document(doc_id: int) -> None:
        if not state.db.delete_document(doc_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found")
        state.reindex()

    @app.post("/ask", response_model=Answer, tags=["ai"])
    def ask(q: Question) -> Answer:
        start = time.perf_counter()
        hits = state.retriever.search(q.question, q.top_k or settings.top_k)
        answer = state.generator.generate(q.question, hits)
        latency = round((time.perf_counter() - start) * 1000, 2)
        top = hits[0].score if hits else 0.0
        state.db.log_query(redact_pii(q.question), top, latency)
        return Answer(
            answer=answer,
            sources=[
                Source(
                    doc_id=h.chunk.doc_id,
                    title=h.chunk.title,
                    snippet=h.chunk.text,
                    score=round(h.score, 3),
                )
                for h in hits
            ],
            model=state.generator.name,
            latency_ms=latency,
        )

    return app


app = create_app()
