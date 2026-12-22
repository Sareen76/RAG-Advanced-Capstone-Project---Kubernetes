# Enterprise Knowledge Assistant · learning guide

Start with [the API](../app/main.py). Search for the word **Before** to compare old and current behavior. The [retired code](previous-code.md) is a commented reference. The existing app already had ingestion, graph routing, retrieval and telemetry. The recent work fixed request handling, cleaned up configuration, added tests and prepared deployment files.

## 1 · What happens before a question arrives?

1. Uvicorn imports app.main. [Settings](../app/config.py) reads environment variables. RAG_API_KEY is the password for your own backend. OPENAI_API_KEY is used for outbound provider calls. Keep both private. The Streamlit server reads the former from its environment.
2. Logfire configures spans. The API now explicitly enables remote export only with a token. The [ingestion command](../app/ingestion/processor.py) follows the same policy. Credentials alone do not demonstrate successful export.
3. make_limiter runs at import time. The old code tried a missing Redis setting and caught the error. The new code uses memory unless REDIS_URL is set and the initial ping succeeds. Redis counts requests per client address. It does not cache answers or embeddings.
4. Python applies decorators from the bottom up. SlowAPI wraps query once, then FastAPI registers that wrapper as POST /query. The earlier implementation registered a new rule on every call. After ten calls, 1 + 2 + ... + 10 = 55 counts had accumulated. Request 11 crossed 60. The corrected test expects 60 accepted requests then one 429. This is a correctness fix, not a throughput benchmark.
5. FastAPI enters lifespan. Before yield, it checks for the shared key, builds NeMo rules and compiles the graph. A missing key stops startup. The old callback merely warned. After yield is where shutdown cleanup would go. The graph still runs synchronously.
6. [Graph construction](../app/agents/graph.py) selects MemorySaver when POSTGRES_URI is absent. PostgreSQL can persist conversation checkpoints. MemorySaver loses them on restart. With multiple workers, each worker has separate in-memory limits and checkpoints.

## 2 · Résumé bullet one — ingestion

Follow process_file in [processor.py](../app/ingestion/processor.py). Ingestion runs separately from /query.

1. Inspect the extension. PDF uses pypdf with a pdfplumber retry for blank pages. DOCX and PPTX use Unstructured, HTML uses BeautifulSoup and TXT uses a text reader. HTML and HTM are the same format.
2. Convert the file to text. [chunk_text](../app/ingestion/chunking/splitter.py) groups paragraphs with a target of 1,500 characters. It does not implement overlap, semantic splitting or a strict size limit. A single long paragraph can exceed the target.
3. Save filename, source type and chunks to local JSON. These are the six [saved records](../processed_data/true).

| File | Chunks |
|---|---:|
| architecture.pptx | 13 |
| cronjobs.docx | 37 |
| job_management.html | 1 |
| monitor_job.docx | 14 |
| parallel_work_queue.txt | 4 |
| pods_autoscale.html | 1 |
| **Total** | **70** |

4. [Embeddings](../app/services/retrieval/embedding.py) convert text into numeric vectors. The code targets 1,024 dimensions. It prefers Jina embeddings and has a local fallback. Use the same embedding model for indexing and queries. Two models with equal vector lengths can assign different meanings to the coordinates.
5. Write points to Qdrant. Each point has an ID, a vector and a payload containing readable text and source metadata. Local JSON exists even if this step fails. Repeating ingestion can duplicate points because new IDs are generated.

**Interview answer.** I verified 70 saved chunks across six documents. Those files cover four formats. I tested PDF extraction separately. The saved count alone cannot prove every vector reached Qdrant.

## 3 · Résumé bullet two — follow a question

Imagine asking “How do Kubernetes CronJobs schedule work?” This is an illustrative route. Actual model decisions vary.

1. The [UI](../ui/app.py) sends q, a conversation UUID and a bearer key. QueryRequest strips whitespace before validating 1–5,000 characters. An omitted thread_id creates a new UUID. Reuse it to continue a conversation. A request_id changes on every call. A shared key plus UUIDs does not enforce per-user ownership.
2. Screening happens before the graph. If allowed, the handler creates the initial [state](../app/agents/state.py) containing messages, current_query, documents, plan and status. The messages field uses operator.add so each turn appends messages. The plan is progress information.
3. The [planner](../app/agents/nodes/planner.py) reads the conversation and produces either CONVERSATIONAL or a search query. The graph uses that value to choose the next node. For a follow-up answerable from history, the graph can skip retrieval.
4. The [retriever](../app/agents/nodes/retriever.py) calls [Qdrant search](../app/services/retrieval/qdrant_service.py). Embed the query, compare it with stored dense vectors and request up to 15 results. BM25 and hybrid search are absent.
5. [Jina reranking](../app/services/retrieval/ranking_service.py) compares the question with those candidate texts and requests five results in relevance order. Responses can carry text, nested text or an index. The nested text check prevents passing a dictionary as a passage. On missing credentials or a caught ranking failure, the fallback uses the first five dense hits. Returning five passages alone cannot prove Jina ran.
6. The [responder](../app/agents/nodes/responder.py) builds a prompt from the question, history and available passages, subject to a character budget. The [client](../app/gateway/client.py) calls OpenAI directly. The default is GPT-5-mini, configurable with OPENAI_MODEL. The earlier Portkey cache status always produced MISS after the bypass, so its unused branch was removed.
7. FastAPI returns the answer, thread ID, plan, status and passage texts. A maximum of five passages out of fifteen means ten fewer passages when all slots are filled. It says nothing about percentage token savings, accuracy or latency.

**Interview answer.** The three nodes are planner, retriever and responder. Qdrant and Jina are calls inside the retriever. Guardrails run before the graph. The second route skips the retriever entirely.

## 4 · Résumé bullet three — reliability and observability

- [NeMo](../app/guardrails/rails.py) generates a reply and the wrapper looks for configured [phrases](../app/guardrails/colang_rules.py). Some greetings can trigger an early reply. The blocked counter therefore includes handled greetings. Phrase matching can miss reworded replies. An uninitialized engine now raises an error instead of allowing an unchecked question.
- A handled question returns HTTP 200 with no sources. A screening exception returns 503 without running the graph. A graph exception returns 500 with a request ID. Invalid credentials return 401, invalid bodies 422 and excess traffic 429. A failed graph image now returns 502 instead of a misleading success.
- Prometheus counters answer “how many?” The histogram records seconds from inside query through screening and graph execution. It excludes earlier validation, throttling and network transit. /metrics requires the bearer key, even for a Prometheus scraper. Hiding a route from API docs would not protect it.
- Logfire spans answer “where did this request spend time?” Look for the query span, planner, retrieval, reranking and synthesis. Local logs showed these stages. Remote delivery was not checked. Review logged questions before using sensitive documents.
- GET / is a process check. The earlier commented health router, connection summary and automatic logging context helper remain inactive. Explicit request IDs still appear in selected logs.

## 5 · Read the 11 tests as experiments

Open [test_capstone.py](../tests/test_capstone.py). A fixture prepares the client and clears counters. A patch temporarily replaces a dependency. An assert states the expected result. Run these from the project root in the activated virtual environment.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -v tests/test_capstone.py
python -m pytest -v tests/test_capstone.py -k routes
```

| Experiment | What is real | What remains unproven |
|---|---|---|
| test_limit | 61 FastAPI calls and actual in-memory SlowAPI counts | Redis or concurrent throughput |
| test_access | Protected endpoints and invalid input | Individual accounts |
| test_guard | Guard wrapper, early return, failure and metric names | Live classification and exact metric increments |
| test_routes | Both graph paths, distinct threads, local Qdrant with 20 synthetic points and the 15-to-5 contract | Provider responses and embeddings are simulated |
| test_archive | Six distinct filenames and 70 stored chunks | Remote indexing |
| test_loader × 5 | Real extraction and chunking of one sample per format | Every file and layout |
| test_nemo_config | Actual engine initialization | Live model decision quality |

Six single tests plus five loader cases give 11. The rate test deliberately simulates a handled query, so 60 successes do not mean 60 live GPT calls. To check your understanding, predict what happens to the route test if top_n changes to 3, and which assertion catches it.

## 6 · Delivery files and remaining work

[README](../README.md) gives setup commands. [.env.example](../.env.example) lists variable names without credentials. Git ignores local credentials. [requirements-api.txt](../requirements-api.txt) records direct API dependency versions. The [Dockerfile](../Dockerfile) installs them and runs Uvicorn as a non-root user. [.dockerignore](../.dockerignore) restricts build inputs. The image contains the API, not the Streamlit client or dataset. [k8s.yaml](../k8s.yaml) describes one replica, a runtime Secret reference, HTTP probes and an internal Service. These files were prepared but deployment has not been demonstrated.

Keep live model quality, cost, cloud indexing, authentication by user, persistent storage, remote traces and container deployment separate from the offline test results. No latency or recall improvement has been measured.
