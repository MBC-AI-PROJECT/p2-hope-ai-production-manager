"""Verified source retrieval, HTTP contract and separate real-model/DB checks."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import os

from fastapi.testclient import TestClient
import numpy as np
import pytest

from backend.api import rag_search
from backend.api.core import ApiError
from backend.db import models as m
from backend.main import create_app
from backend.rag.ingest_policies import ingest
from backend.rag.policy_documents import load_policies
from backend.rag.search import SearchEngine, SearchUnavailable
from test_be03_write_api import credentials, database, headers
from test_be02_postgresql import add

URL = "/api/v1/rag/search"
BODY = {"query": "견적 수수료와 세금", "project_id": "PRJ-003"}


class FakeModel:
    def __init__(self, score=1.0):
        self.calls = []
        self.score = score

    def encode(self, texts, **kwargs):
        assert kwargs["normalize_embeddings"]
        self.calls.append(tuple(texts))
        matrix = np.zeros((len(texts), 1024), dtype=np.float32)
        matrix[:, 0] = self.score if texts == [BODY["query"]] else 1
        matrix[:, 1] = np.sqrt(1 - matrix[:, 0] ** 2)
        return matrix


def test_deterministic_ranking_and_concurrent_cache():
    model = FakeModel()
    loads = []
    docs = list(load_policies().values())

    def load():
        loads.append(True)
        return model

    engine = SearchEngine(load)
    assert engine.rank("empty", []) == [] and not loads
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: engine.rank(BODY["query"], docs[::-1]), range(3)))
    assert len(loads) == 1
    assert sum(len(batch) == 5 for batch in model.calls) == 1
    assert all(row == results[0] for row in results)
    assert [doc.source_id for doc, _ in results[0]] == [f"POL-0{i}" for i in range(1, 6)]
    assert all(score == 1.0 for _, score in results[0])
    altered = [replace(docs[0], text=docs[0].text + "dummy"), *docs[1:]]
    engine.rank(BODY["query"], altered)
    assert sum(len(batch) == 5 for batch in model.calls) == 2


def test_model_unavailable_and_invalid_shape():
    docs = list(load_policies().values())

    def missing():
        raise OSError("private path")

    with pytest.raises(SearchUnavailable, match="Local embedding") as failure:
        SearchEngine(missing).rank("query", docs)
    assert "private path" not in str(failure.value)

    class BadModel:
        def encode(self, texts, **kwargs):
            return np.ones((len(texts), 2))

    with pytest.raises(SearchUnavailable):
        SearchEngine(BadModel).rank("query", docs)


def test_api_validation_and_scope(credentials):
    with TestClient(create_app()) as client:
        operation = client.get("/openapi.json").json()["paths"][URL]["post"]
        assert operation["operationId"] == "B12"
        assert operation["security"] == [{"DemoWriteToken": []}]
        assert client.post(URL, json=BODY).status_code == 401
        assert client.post(URL, json=BODY, headers=headers(credentials, "READ")).status_code == 403
        assert client.post(URL, json=BODY, headers={"Authorization": credentials["AGENT"]}).status_code == 422
        for value in (0, 6, True, "2", 2.0):
            assert client.post(URL, json=dict(BODY, top_k=value), headers=headers(credentials)).status_code == 422
        for query in ("", "  ", "x"*513):
            assert client.post(URL, json=dict(BODY, query=query), headers=headers(credentials)).status_code == 422
        assert client.post(URL, content='{"query":"a","query":"b"}', headers={
            **headers(credentials), "Content-Type": "application/json"}).status_code == 422


def test_search_service_low_relevance_and_replay(monkeypatch):
    docs = list(load_policies().values())
    monkeypatch.setattr(rag_search, "verified_corpus", lambda db: docs)
    monkeypatch.setattr(rag_search, "engine", SearchEngine(lambda: FakeModel(0.2)))
    request = rag_search.SearchRequest(query=BODY["query"])
    empty = rag_search.search(None, "AGENT", "request", request, None)
    assert empty.model_dump() == {"matches": [], "needs_review": True}
    rag_search.revalidate_replay(None, "AGENT", "request", request, None, {"data": empty.model_dump()})
    monkeypatch.setattr(rag_search, "engine", SearchEngine(FakeModel))
    result = rag_search.search(None, "AGENT", "request", request.model_copy(update={"top_k": 2}), None)
    assert len(result.matches) == 2 and not result.needs_review
    with pytest.raises(ApiError) as failure:
        rag_search.revalidate_replay(None, "AGENT", "request", request, None, {"data": empty.model_dump()})
    assert failure.value.status == 409


def test_pinned_cpu_model():
    if os.getenv("P2_RUN_RAG_MODEL_TESTS") != "1":
        pytest.skip("Set P2_RUN_RAG_MODEL_TESTS=1 to verify the cached CPU model")
    docs = list(load_policies().values())
    engine = SearchEngine()
    actual = engine.rank("승인 이후 메일 수신자를 변경하면 재승인이 필요한가요?", docs)
    assert len(actual) == 5 and actual[0][0].source_id == "POL-04"
    assert actual[0][1] >= rag_search.DEMO_THRESHOLD
    assert [score for _, score in actual] == sorted((score for _, score in actual), reverse=True)
    assert engine.rank("승인 이후 메일 수신자를 변경하면 재승인이 필요한가요?", docs[::-1]) == actual


def test_postgres_search_scope_and_invalidated_replay(database, credentials, monkeypatch):
    engine, client = database
    monkeypatch.setattr(rag_search, "engine", SearchEngine(FakeModel))
    request = headers(credentials, "AGENT", "b12-once")
    empty = client.post(URL, json=BODY, headers=request)
    assert empty.status_code == 200 and empty.json()["data"] == {"matches": [], "needs_review": True}
    with engine.begin() as db:
        ingest(db)
        db.execute(m.project.update().where(m.project.c.id == "PRJ-001").values(synthetic=False))
        add(db, m.source, id="PRIVATE", project_id="PRJ-002", uri="synthetic:private", title="Private fixture",
            synthetic=True, review_status="synthetic_local", source_hash="a"*64)
        add(db, m.chunk, id="PRIVATE-CHUNK", source_id="PRIVATE", text="Protected test fixture",
            ordinal=0, source_hash="a"*64)
    assert client.post(URL, json=BODY, headers=request).status_code == 409
    assert client.post(URL, json=dict(BODY, top_k=1), headers=request).json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert client.post(URL, json=dict(BODY, project_id="PRJ-001"), headers=headers(credentials)).status_code == 404
    assert client.post(URL, json=dict(BODY, project_id="MISSING"), headers=headers(credentials)).status_code == 404

    request = headers(credentials, "AGENT", "fresh")
    response = client.post(URL, json=BODY, headers=request)
    assert response.status_code == 200
    values = response.json()["data"]["matches"]
    documents = load_policies()
    assert len(values) == 5 and {row["source_id"] for row in values} == set(documents)
    for row in values:
        doc = documents[row["source_id"]]
        assert (row["text"], row["chunk_id"], row["uri"]) == (doc.text, doc.chunk_id, doc.uri)
    assert client.post(URL, json=BODY, headers=request).json() == response.json()

    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.source_id == "POL-01").values(text="changed"))
    for key in (request, headers(credentials, "AGENT")):
        failure = client.post(URL, json=BODY, headers=key)
        assert failure.status_code == 503 and "changed" not in failure.text
