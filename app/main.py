# ============================================================
# CRITICAL: logfire MUST be configured before ALL other imports
# so that spans from all modules are captured from the start.
# ============================================================
import logfire

from app.config import settings

# Logfire v2 EU tokens start with "pylf_v2_eu_" and must send spans to the
# EU endpoint. If no base URL is configured, infer it from the token prefix
# so the same .env works locally and inside Docker without manual overrides.
_logfire_base_url = settings.LOGFIRE_BASE_URL
if not _logfire_base_url and settings.LOGFIRE_TOKEN:
    if settings.LOGFIRE_TOKEN.startswith("pylf_v2_eu_"):
        _logfire_base_url = "https://logfire-eu.pydantic.dev"

logfire.configure(
    token=settings.LOGFIRE_TOKEN,
    # Remote export is opt-in. Local traces still work without a token.
    send_to_logfire=bool(settings.LOGFIRE_TOKEN),
    advanced=logfire.AdvancedOptions(base_url=_logfire_base_url) if _logfire_base_url else None,
)

# Now safe to import app modules - logfire is already active
import time
import uuid
import secrets
from contextlib import asynccontextmanager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field, field_validator

from app.agents.graph import build_graph
from app.guardrails.rails import guard, initialize_rails

# Custom Prometheus metrics
RAG_REQUESTS_TOTAL = Counter(
    "rag_requests_total",
    "Total number of /query requests",
    ["status"],
)
RAG_REQUEST_DURATION = Histogram(
    "rag_request_duration_seconds",
    "Latency of /query requests in seconds",
)
GUARDRAILS_BLOCKS_TOTAL = Counter(
    "guardrails_blocks_total",
    "Number of requests blocked or allowed by guardrails",
    ["blocked"],
)

_security = HTTPBearer(auto_error=False)


# Before: RedisStorage(settings.redis_url) raised AttributeError without that setting.
# Now: use memory by default. Only probe Redis when a URL was supplied.
def make_limiter():
    storage = "memory://"
    if settings.redis_url:
        from redis import Redis
        try:
            with Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2) as client:
                client.ping()
            storage = settings.redis_url
        except Exception:
            logfire.warning("Redis unavailable, using per-worker limits")
    return Limiter(key_func=get_remote_address, storage_uri=storage)


limiter = make_limiter()


# Before: if not settings.API_KEY: return None  (anonymous access)
# Now: require a shared bearer key. It authenticates the client, not individual users.
def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(_security)):
    if not settings.API_KEY:
        raise HTTPException(503, "API authentication unavailable")
    if not credentials or not secrets.compare_digest(credentials.credentials.encode(), settings.API_KEY.encode()):
        logfire.warning("🔒 Unauthorized /query request: invalid or missing API key.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


# Before: @app.on_event("startup")
# Now: run initialization once per worker before yield. Startup fails without a key.
@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.API_KEY:
        raise RuntimeError("Set RAG_API_KEY before starting the API")
    initialize_rails()
    app.state.rag_agent = build_graph()
    yield


app = FastAPI(title="Enterprise Knowledge Assistant", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
# Before: include_in_schema=False only hid the URL from API docs.
# The dependency now checks the bearer key on every metrics scrape.
Instrumentator().instrument(app).expose(
    app, endpoint="/metrics", include_in_schema=False, dependencies=[Depends(verify_api_key)]
)


class QueryRequest(BaseModel):
    # Before: q: str accepted blank input. Strip whitespace before checking length.
    q: str = Field(min_length=1, max_length=5000)
    # Before: thread_id: Optional[str] = "default_user" shared one history.
    # A factory creates a fresh UUID only when omitted. Reuse it for follow-ups.
    thread_id: uuid.UUID = Field(default_factory=uuid.uuid4)

    @field_validator("q", mode="before")
    @classmethod
    def trim_question(cls, value):
        return value.strip() if isinstance(value, str) else value


@app.get("/")
def home():
    return {"message": "Enterprise LangGraph RAG API is live."}


@app.get("/graph")
def get_graph_image(_api_key: str = Depends(verify_api_key)):
    """
    Returns the Mermaid image of the agent's workflow.
    """
    try:
        png_bytes = app.state.rag_agent.get_graph().draw_mermaid_png()
        return Response(content=png_bytes, media_type="image/png")
    except Exception as exc:
        # Before: returning an error dictionary still sent HTTP 200.
        # Now: signal rendering failure without sending exception details to the caller.
        raise HTTPException(502, "Graph rendering failed") from exc


# Before, inside each request: return limiter.limit(rule)(func)(*args, **kwargs)
# That registered duplicate limits. Decorating once counts each request once.
@app.post("/query")
@limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
def query(
    request: Request,
    body: QueryRequest,
    _api_key: str = Depends(verify_api_key),
):
    """
    Runs the LangGraph RAG pipeline synchronously.
    Returns the final answer, thought process, status, and sources.
    """
    q = body.q
    thread_id = str(body.thread_id)
    request_id = str(uuid.uuid4())

    start = time.perf_counter()
    with logfire.span("🔍 /query", request_id=request_id, thread_id=thread_id):
        # Gate: run guardrails synchronously so blocked requests never run the graph.
        try:
            # Before: guard(q) ran outside error handling. On failure return 503 and skip the graph.
            # A valid guard reply is different: it returns HTTP 200 with no sources.
            rail_fired, rail_response = guard(q)
        except Exception as exc:
            RAG_REQUESTS_TOTAL.labels(status="guard_error").inc()
            RAG_REQUEST_DURATION.observe(time.perf_counter() - start)
            logfire.error("Screening unavailable", request_id=request_id)
            raise HTTPException(503, "Screening unavailable") from exc
        if rail_fired:
            GUARDRAILS_BLOCKS_TOTAL.labels(blocked="true").inc()
            RAG_REQUESTS_TOTAL.labels(status="blocked").inc()
            RAG_REQUEST_DURATION.observe(time.perf_counter() - start)
            logfire.info("🛡️ Request blocked by guardrails", request_id=request_id, thread_id=thread_id)
            return {
                "question": q,
                "thread_id": thread_id,
                "answer": rail_response,
                "thought_process": ["Intent: Guardrails Fired", "Retrieval: Skipped"],
                "status": "Blocked by guardrails.",
                "sources": [],
            }

        GUARDRAILS_BLOCKS_TOTAL.labels(blocked="false").inc()

        try:
            rag_agent = app.state.rag_agent
            initial_state = {
                "messages": [{"role": "user", "content": q}],
                "current_query": q,
                "documents": [],
                "plan": ["Start"],
                "status": "Initializing Graph...",
            }
            # The thread ID selects saved messages. The request ID only identifies this HTTP call.
            config = {"configurable": {"thread_id": thread_id}}
            final_output = rag_agent.invoke(initial_state, config=config)

            RAG_REQUESTS_TOTAL.labels(status="success").inc()
            RAG_REQUEST_DURATION.observe(time.perf_counter() - start)
            logfire.info(
                "✅ RAG pipeline completed",
                request_id=request_id,
                thread_id=thread_id,
            )
            return {
                "question": q,
                "thread_id": thread_id,
                "answer": final_output.get("final_answer"),
                "thought_process": final_output.get("plan"),
                "status": final_output.get("status"),
                "sources": final_output.get("documents", []),
            }
        except Exception as e:
            RAG_REQUESTS_TOTAL.labels(status="error").inc()
            RAG_REQUEST_DURATION.observe(time.perf_counter() - start)
            logfire.error(
                f"❌ RAG pipeline failed: {e}",
                request_id=request_id,
                thread_id=thread_id,
            )
            return JSONResponse(
                status_code=500,
                content={
                    "request_id": request_id,
                    "status": "error",
                    "message": "Failed to process request. Please try again later.",
                },
            )