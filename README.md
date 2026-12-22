# Enterprise Knowledge Assistant

A FastAPI and LangGraph assistant for technical documentation. It can answer follow-ups from conversation history or search the document collection for fresh evidence. The Streamlit client keeps a conversation UUID across turns.

**5 input formats · 3 graph nodes · 15 retrieval candidates → up to 5 passages · 11 passing offline tests**

[Step-by-step code walkthrough](docs/walkthrough.md) · [Commented previous code](docs/previous-code.md)

## How a question moves through the system

```mermaid
flowchart LR
    A[Streamlit or HTTP] --> B[FastAPI]
    B --> C{NeMo screening}
    C -->|Handled| D[Early reply]
    C -->|Continue| E{Planner}
    E -->|History sufficient| H[Responder]
    E -->|Search needed| F[Retriever]
    F --> G[Qdrant dense search]
    G --> I[Jina Reranker v3]
    I --> H
    H --> J[Answer and passages]
```

The [graph](app/agents/graph.py) has three nodes. The planner chooses a route, the retriever searches and reranks passages, and the responder generates the answer. GPT-5-mini is the default model. If reranking fails, the retriever can use the leading dense results. The API returns passage text, without verified page citations.

## Evidence and limitations

| Check | Result |
| --- | --- |
| [Document loaders](app/ingestion/loaders) | Extracted and chunked one local sample each of PDF, DOCX, PPTX, HTML and TXT |
| [Saved ingestion outputs](processed_data/true) | 70 chunks across 6 distinct documents in 4 formats. PDF was tested separately |
| [Routing and retrieval](tests/test_capstone.py) | Local Qdrant searched 20 synthetic vectors. The test verified 15 candidates, a top-5 request and the returned order. The conversation route skipped search |
| Screening | NeMo initialized with the project rules. Simulated block and failure responses both prevented graph execution |
| API | 60 consecutive requests accepted from one test client. Request 61 returned HTTP 429. Missing credentials returned 401 |
| Observability | Prometheus exposed guard counts and latency. Logfire traced the local query path |

The offline suite uses simulated embedding, ranking and generation responses. Saved JSON is written before Qdrant indexing, so it cannot establish remote indexing success. Live answer quality, screening accuracy, cloud traces and latency improvements have yet to be measured.

## Reproduce the tests

From the repository root in PowerShell with Python 3.12 or newer, create a clean environment. The tests use the included DATA and processed_data files.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.txt pytest httpx pypdf pdfplumber beautifulsoup4 "unstructured[docx,pptx]" streamlit
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -q tests
```

Run the suite in its own process. It substitutes test settings and requires no paid API calls. The recorded run used an existing Windows Python 3.14 environment. A fresh Linux build remains unverified.

## Run the assistant

Copy [.env.example](.env.example) to .env only if you have no existing configuration. Generate a strong RAG_API_KEY locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Put it in the API and UI environments. Never commit credentials.

Set OPENAI_API_KEY, JINA_API_KEY and QDRANT_CLUSTER_ENDPOINT. Set QDRANT_API_KEY for authenticated Qdrant. Use an isolated test cluster for ingestion. Live requests may incur charges and send questions or document excerpts to providers. Use approved data.

```powershell
# Optional initial indexing into kubernetes_rag. Repeated imports can duplicate points.
python -m app.ingestion.processor DATA/true_data true
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# In a second activated terminal
python -m streamlit run ui/app.py
```

Visit [API docs](http://127.0.0.1:8000/docs) and authorize with RAG_API_KEY. Try POST /query with this body.

```json
{"q":"How does a Kubernetes CronJob schedule a Job?"}
```

Reuse the returned thread_id UUID for follow-ups. Omit it for a new conversation. A shared bearer key does not establish per-user ownership. Keep this demo private. GET / checks the web process only. GET /metrics and GET /graph require the bearer key.

By default, checkpoints and rate counters live in one process. Restarting clears them. POSTGRES_URI enables durable checkpoints and REDIS_URL enables shared rate counters when reachable. Review fallback logs before scaling. Redis is used for limits only. Configure LOGFIRE_TOKEN for remote traces after reviewing the sensitivity of logged queries.

## Local Docker and Kubernetes

The [Dockerfile](Dockerfile) packages the API only. Use a pre-indexed Qdrant instance reachable from the container. Put only required runtime variables in a private api.env file using plain KEY=value lines. Keep the file outside Git. The image and [manifest](k8s.yaml) are provided for local validation. No hosted cluster is required.

```powershell
docker build -t knowledge-api:local .
docker run --rm --env-file api.env -p 127.0.0.1:8000:8000 knowledge-api:local
```

For Kubernetes, stop the standalone container first. With Docker, kind and kubectl installed, create a disposable local cluster and target its context explicitly.

```powershell
kind create cluster --name rag
kind load docker-image knowledge-api:local --name rag
kubectl --context kind-rag create secret generic knowledge-api-env --from-env-file=api.env
kubectl --context kind-rag apply -f k8s.yaml
kubectl --context kind-rag rollout status deployment/knowledge-api
kubectl --context kind-rag port-forward service/knowledge-api 8000:8000
```

Check GET / and then an authenticated query. The manifest uses one replica, a local image and an internal service. The HTTP probe checks process availability only. No cluster rollout has been verified.
