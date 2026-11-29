from app.guardrails import redact_pii
from app.retriever import TfidfRetriever, split_sentences, tokenize


def test_tokenize_drops_stopwords():
    assert tokenize("What is the VPN policy?") == ["vpn", "policy"]


def test_split_sentences():
    assert split_sentences("One. Two! Three?") == ["One.", "Two!", "Three?"]


def test_retriever_ranks_relevant_chunk_first():
    r = TfidfRetriever()
    r.fit(
        [
            {"id": 1, "title": "Cats", "content": "Cats sleep a lot. They like fish."},
            {"id": 2, "title": "Servers", "content": "Servers need patching every month."},
        ]
    )
    hits = r.search("how often to patch servers")
    assert hits[0].chunk.doc_id == 2


def test_redact_pii():
    text = "Mail jane.doe@example.com or call +49 151 2345678, IBAN DE89370400440532013000"
    out = redact_pii(text)
    assert "example.com" not in out
    assert "[EMAIL]" in out and "[PHONE]" in out and "[IBAN]" in out
