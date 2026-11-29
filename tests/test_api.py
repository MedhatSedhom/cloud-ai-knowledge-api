def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "documents": 6}


def test_ask_returns_grounded_answer(client):
    r = client.post("/ask", json={"question": "How many days can I work remotely?"})
    assert r.status_code == 200
    body = r.json()
    assert "three days" in body["answer"]
    assert body["sources"][0]["title"] == "Remote work policy"
    assert body["model"] == "extractive-local"


def test_ask_unknown_topic(client):
    r = client.post("/ask", json={"question": "Quantum zebra migration?"})
    assert r.status_code == 200
    assert "could not find" in r.json()["answer"]


def test_ask_validation(client):
    assert client.post("/ask", json={"question": "x"}).status_code == 422
    assert client.post("/ask", json={"question": "a" * 501}).status_code == 422


def test_document_crud_and_reindex(empty_client):
    c = empty_client
    r = c.post(
        "/documents",
        json={
            "title": "Parking",
            "content": "Parking spots are on level minus two.",
            "tags": ["x"],
        },
    )
    assert r.status_code == 201
    doc_id = r.json()["id"]
    assert c.get(f"/documents/{doc_id}").json()["title"] == "Parking"

    ans = c.post("/ask", json={"question": "Where are the parking spots?"}).json()
    assert "level minus two" in ans["answer"]

    assert c.delete(f"/documents/{doc_id}").status_code == 204
    assert c.get(f"/documents/{doc_id}").status_code == 404
    assert c.delete(f"/documents/{doc_id}").status_code == 404


def test_metrics_counts_queries(client):
    client.post("/ask", json={"question": "hotel cost per night"})
    m = client.get("/metrics").json()
    assert m["queries_total"] == 1
    assert m["documents_total"] == 6
    assert m["chunks_indexed"] > 6
