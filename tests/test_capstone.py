"""Run in a separate pytest process. No external services or real credentials."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient, models

# Set test values before importing settings. Run in a separate process to isolate these changes.
os.environ.update(OPENAI_MODEL="", RAG_API_KEY="offline", OPENAI_API_KEY="offline", JINA_API_KEY="offline",
                  QDRANT_CLUSTER_ENDPOINT="http://localhost:6333", QDRANT_API_KEY="",
                  LOGFIRE_TOKEN="", REDIS_URL="", POSTGRES_URI="", RATE_LIMIT_PER_MINUTE="60")
with patch("qdrant_client.QdrantClient"):
    import app.main as api
    from app.services.retrieval import qdrant_service as search
from app.agents.nodes import planner, responder
from app.guardrails import rails

AUTH = {"Authorization": "Bearer offline"}


@pytest.fixture
def client():
    api.limiter.reset()
    with patch.object(api, "initialize_rails"), TestClient(api.app) as c:
        yield c


def test_limit(client):
    with patch.object(api, "guard", return_value=(True, "blocked")):
        codes = [client.post("/query", headers=AUTH, json={"q": "x"}).status_code for _ in range(61)]
        assert codes == [200] * 60 + [429]


def test_access(client):
    assert client.post("/query", json={"q": "session-marker-73"}).status_code == 401
    assert client.get("/metrics").status_code == 401
    assert client.get("/graph").status_code == 401
    for q in ["   ", "x"*5001]:
        assert client.post("/query", headers=AUTH, json={"q": q}).status_code == 422


def test_guard(client):
    with patch.object(rails, "_rails") as engine, patch.object(api.app.state.rag_agent, "invoke") as graph:
        engine.generate.return_value = {"content": rails.RAIL_INDICATORS[0]}
        assert client.post("/query", headers=AUTH, json={"q":"x"}).json()["sources"] == []
        engine.generate.side_effect = RuntimeError()
        assert client.post("/query", headers=AUTH, json={"q":"x"}).status_code == 503
        graph.assert_not_called()
    metrics = client.get("/metrics", headers=AUTH).text
    assert 'guardrails_blocks_total{blocked="true"}' in metrics
    assert 'rag_request_duration_seconds_count' in metrics


# Real graph and in-memory Qdrant. Fake model replies make the expected order deterministic.
def test_routes(client):
    db = QdrantClient(":memory:")
    collection = api.settings.QDRANT_COLLECTION
    db.create_collection(collection, vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    db.upsert(collection, [models.PointStruct(id=i, vector=[1., float(i)], payload={"text":str(i)}) for i in range(20)])
    reply = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="answer"))])
    with (patch.object(api,"guard",return_value=(False,None)), patch.object(search,"client",db),
          patch.object(search,"embed_query",return_value=[1.,0.]) as embed,
          patch.object(planner,"llm") as llm, patch("requests.post") as jina,
          patch.object(responder.openai_client.chat.completions,"create",return_value=reply) as gen):
        llm.invoke.return_value.content = "CONVERSATIONAL"
        first = client.post("/query",headers=AUTH,json={"q":"session-marker-73"}).json()
        assert first["answer"] == "answer"
        embed.assert_not_called()
        llm.invoke.return_value.content = "technical"
        jina.return_value.json.return_value = {"results":[{"index":i} for i in range(4,-1,-1)]}
        second = client.post("/query",headers=AUTH,json={"q":"pods"}).json()
        assert second["thread_id"] != first["thread_id"]
        assert "session-marker-73" not in llm.invoke.call_args.args[0]
        body = jina.call_args.kwargs["json"]
        assert (len(body["documents"]),body["top_n"],body["model"]) == (15,5,"jina-reranker-v3")
        assert second["sources"] == [f"CONTENT: {i}" for i in range(4,-1,-1)]
        assert gen.call_args.kwargs["model"] == "gpt-5-mini"
    db.close()


def test_archive():
    records = [json.loads(p.read_bytes()) for p in Path("processed_data").rglob("*.json")]
    assert len({r["filename"] for r in records}) == 6
    assert sum(len(r["chunks"]) for r in records) == 70


# One function runs five times, once per format. This is why six test functions yield 11 cases.
@pytest.mark.parametrize("ext", ["pdf","docx","pptx","html","txt"])
def test_loader(ext):
    from app.ingestion.loaders.pdf import parse_pdf
    from app.ingestion.loaders.office import parse_office
    from app.ingestion.loaders.text import parse_text
    from app.ingestion.loaders.html import parse_html
    from app.ingestion.chunking.splitter import chunk_text
    parse = dict(pdf=parse_pdf,docx=parse_office,pptx=parse_office,html=parse_html,txt=parse_text)[ext]
    path = min(Path("DATA").rglob("*."+ext),key=lambda p:p.stat().st_size)
    assert chunk_text(parse(str(path)))

def test_nemo_config():
    with patch.object(rails, "_rails", None):
        rails.initialize_rails()
        assert rails._rails is not None
