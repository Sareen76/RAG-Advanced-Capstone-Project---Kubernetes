# Previous code, commented out

This is a study copy of removed lines compared with the last Git commit. Each block shows the original starting line. Read the current file alongside it. Some lines were already commented out in Git, including guardrails. Changes made between commits may be absent. The untracked guardrails module has no earlier Git version. Do not paste entire blocks back into the application.


### app/agents/nodes/planner.py · original line 6

    # # Portkey-backed LLM: fallback + cache + retry — same .invoke() interface as ChatOpenAI

### app/agents/nodes/responder.py · original line 6

    # from app.gateway.client import MODEL_NAME, extract_cache_status, portkey_client

### app/agents/nodes/responder.py · original line 12

    #     Uses the native Portkey client (not LangChain) so we can read the
    #     x-portkey-cache-status response header and surface Cache: Hit in the UI.

### app/agents/nodes/responder.py · original line 46

    #                 logfire.warning("Context truncated to fit Groq TPM limits.")

### app/agents/nodes/responder.py · original line 67

    #             cache_status = extract_cache_status(response)
    #             is_cache_hit = cache_status == "HIT"
    #             if is_cache_hit:
    #                 logfire.info("⚡ Gateway Cache Hit — response served from Portkey cache.")
    #                 plan_update = state["plan"] + ["Cache: Hit ⚡"]
    #                 status = "Cache hit — instant response."
    #             else:
    #                 logfire.info("✅ Response synthesised via LLM.")
    #                 plan_update = state["plan"]
    #                 status = "Response generated."

### app/agents/nodes/responder.py · original line 81

    #                 "status": status,
    #                 "plan": plan_update,

### app/agents/nodes/responder.py · original line 99

    #     return portkey_client.chat.completions.create(

### app/config.py · original line 22

    #     LOGFIRE_TOKEN: str | None = None
    #     LOGFIRE_BASE_URL: str | None = None  # e.g. https://logfire-eu.pydantic.dev for EU tokens

### app/gateway/client.py · original line 7

    # MODEL_NAME = "gpt-6-luna"

### app/gateway/client.py · original line 11

    # portkey_client = OpenAI(

### app/gateway/client.py · original line 32

    # def extract_cache_status(response) -> str:
    #     """Preserve compatibility with existing cache tracking."""
    #     return "MISS"
    # # from langchain_openai import ChatOpenAI
    # # from openai import AsyncOpenAI, OpenAI
    # # from portkey_ai import PORTKEY_GATEWAY_URL, createHeaders
    # # from app.config import settings
    # # # Portkey routing strategy:
    # # #   - Primary/fallback logic lives in a Portkey saved config (required when
    # # #     block_inline_config is enabled on the workspace).
    # # #   - We reference that config via the x-portkey-config-id header.
    # # #   - The inline config dict approach is disabled for this account, so all
    # # #     retry/fallback/cache behavior must be configured inside the Portkey UI.
    # # def _make_headers(feature: str = "rag") -> dict:
    # #     """Build Portkey headers that reference the primary saved config by ID."""
    # #     if not settings.PORTKEY_PRIMARY_CONFIG_ID:
    # #         raise ValueError(
    # #             "PORTKEY_PRIMARY_CONFIG_ID is not set in .env. "
    # #             "Get the real pc-... ID from the Portkey dashboard or "
    # #             "run: PYTHONPATH=. python scripts/list_portkey_configs.py"
    # #         )
    # #     return createHeaders(
    # #         api_key=settings.PORTKEY_API_KEY,
    # #         config_id=settings.PORTKEY_PRIMARY_CONFIG_ID,
    # #         metadata={
    # #             "feature": feature,
    # #             "_user": "rag-system",
    # #             "environment": "production",
    # #         },
    # #     )
    # # # OpenAI-compatible client routed through Portkey.
    # # # We use the OpenAI SDK directly because the native Portkey SDK does not
    # # # surface a first-class config_id constructor parameter; the header-based
    # # # approach works reliably with block_inline_config enabled.
    # # portkey_client = OpenAI(
    # #     api_key=settings.PORTKEY_API_KEY,
    # #     base_url=PORTKEY_GATEWAY_URL,
    # #     default_headers=_make_headers(),
    # # )
    # # def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    # #     """
    # #     Returns a Portkey-backed ChatOpenAI - a drop-in for LangChain nodes.
    # #     Why ChatOpenAI:
    # #       Portkey is a proxy. It exposes an OpenAI-compatible endpoint at PORTKEY_GATEWAY_URL.
    # #       ChatOpenAI supports base_url (points at Portkey) and default_headers (passes Portkey
    # #       auth + saved-config reference). The @slug/model-name format is Portkey-specific - the
    # #       upstream provider's own client does not understand it. Portkey is just in the middle.
    # #     """
    # #     return ChatOpenAI(
    # #         api_key=settings.PORTKEY_API_KEY,
    # #         base_url=PORTKEY_GATEWAY_URL,
    # #         model=f"@{settings.PORTKEY_PRIMARY_SLUG}/gpt-5-mini",
    # #         default_headers=_make_headers(feature),
    # #     )
    # # def get_async_openai_client(feature: str = "rag") -> AsyncOpenAI:
    # #     """
    # #     Returns an async OpenAI client that routes through the Portkey gateway.
    # #     Use this for non-LangChain async LLM calls (e.g. async FastAPI endpoints).
    # #     """
    # #     return AsyncOpenAI(
    # #         api_key=settings.PORTKEY_API_KEY,
    # #         base_url=PORTKEY_GATEWAY_URL,
    # #         default_headers=_make_headers(feature),
    # #     )
    # # def extract_cache_status(response) -> str:
    # #     """
    # #     Pull x-portkey-cache-status from the response.
    # #     The OpenAI SDK does not expose raw headers on parsed responses, so cache
    # #     hit/miss tracking is best-effort. We inspect common attribute paths and
    # #     fall back to 'MISS'.
    # #     """
    # #     for attr in ("_raw_response", "_response", "_http_response", "headers"):
    # #         raw = getattr(response, attr, None)
    # #         if raw is not None:
    # #             headers = getattr(raw, "headers", None)
    # #             if headers is not None:
    # #                 status = headers.get("x-portkey-cache-status", "")
    # #                 if status:
    # #                     return status.upper()
    # #     return "MISS"

### app/ingestion/processor.py · original line 23

    # logfire.configure(service_name="enterprise-ingestion-service")

### app/main.py · original line 25

    # from typing import Optional

### app/main.py · original line 32

    # from pydantic import BaseModel

### app/main.py · original line 35

    # # from app.guardrails import guard, initialize_rails
    # # from app.health import router as health_router
    # # from app.logging import set_request_id
    # # from app.services.health.connection_checker import check_all_connections, log_connection_summary

### app/main.py · original line 50

    # # GUARDRAILS_BLOCKS_TOTAL = Counter(
    #     # "guardrails_blocks_total",
    #     # "Number of requests blocked or allowed by guardrails",
    #     # ["blocked"],
    # # )

### app/main.py · original line 59

    # def _init_rate_limiter():
    #     """Initialize rate limiting. Use Redis in production; fall back to in-memory storage locally."""
    #     from limits.storage import RedisStorage
    #     from slowapi import Limiter
    #     from slowapi.errors import RateLimitExceeded
    #     from slowapi.extension import _rate_limit_exceeded_handler
    #     from slowapi.util import get_remote_address

### app/main.py · original line 67

    #     try:
    #         storage = RedisStorage(settings.redis_url)
    #         # `storage.check()` returns False silently on some failures; ping the
    #         # underlying Redis client so we only use Redis when it is really reachable.
    #         if not storage.check() or not storage.storage.ping():
    #             raise ConnectionError("Redis did not respond to ping")
    #         app.state.limiter = Limiter(key_func=get_remote_address, storage_uri=settings.redis_url)
    #         app.state.rate_limiter_storage = "redis"
    #         logfire.info("🚦 Rate limiting initialized via Redis.")
    #     except Exception as e:
    #         app.state.limiter = Limiter(key_func=get_remote_address)
    #         app.state.rate_limiter_storage = "memory"
    #         logfire.warning(f"⚠️ Redis unavailable ({e}); using in-memory rate limiting.")

### app/main.py · original line 81

    #     app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    #     return True

### app/main.py · original line 86

    #     """
    #     Require a valid bearer token when RAG_API_KEY is configured.
    #     In development, omit RAG_API_KEY to disable authentication.
    #     """

### app/main.py · original line 91

    #         # Development mode: no API key required.
    #         return None
    #     if not credentials or credentials.credentials != settings.API_KEY:

### app/main.py · original line 104

    # def _get_limiter_rule(times: int, seconds: int) -> str:
    #     """Convert times/seconds into a slowapi limit string, e.g. '20/minute'."""
    #     if seconds % 60 == 0:
    #         return f"{times}/{seconds // 60}minute"
    #     if seconds % 3600 == 0:
    #         return f"{times}/{seconds // 3600}hour"
    #     return f"{times}/{seconds}second"
    # class _AppLimiter:
    #     """
    #     Thin wrapper around the Limiter instance that is initialized at startup.
    #     Allows routes to be decorated at import time while the real limiter
    #     (Redis-backed or in-memory) is configured in startup_event.
    #     """
    #     def limit(self, rule_or_callable):
    #         def decorator(func):
    #             import functools
    #             @functools.wraps(func)
    #             def wrapper(*args, **kwargs):
    #                 limiter = getattr(app.state, "limiter", None)
    #                 if limiter is None:
    #                     return func(*args, **kwargs)
    #                 rule = rule_or_callable() if callable(rule_or_callable) else rule_or_callable
    #                 # Build the slowapi wrapper at request time so the limiter
    #                 # instance and storage backend are always current.
    #                 return limiter.limit(rule)(func)(*args, **kwargs)
    #             return wrapper
    #         return decorator
    # app_limiter = _AppLimiter()
    # def rate_limit(times: int = None, seconds: int = None):
    #     """
    #     Decorator factory that applies slowapi rate limiting using the limiter
    #     initialized at startup. Falls back to a no-op if the limiter is missing.
    #     The rule is resolved at request time so settings can be overridden in tests.
    #     """
    #     def _resolve_rule() -> str:
    #         t = times or settings.RATE_LIMIT_PER_MINUTE
    #         s = seconds or 60
    #         return _get_limiter_rule(t, s)
    #     return app_limiter.limit(_resolve_rule)
    # # Initialize FastAPI
    # app = FastAPI(title="Enterprise Agentic RAG API")
    # # app.include_router(health_router)
    # # Expose Prometheus metrics at /metrics with default request instrumentation.
    # Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
    # @app.on_event("startup")
    # def startup_event():
    #     # initialize_rails()
    #     # Build the agent graph with the production checkpointer (Postgres by default).

### app/main.py · original line 173

    #     app.state.rate_limiter_enabled = _init_rate_limiter()

### app/main.py · original line 175

    #     # Verify all external dependencies are reachable.
    #     # connection_results = check_all_connections()
    #     # all_healthy = log_connection_summary(connection_results)
    #     # if settings.STRICT_STARTUP and not all_healthy:
    #         # failed = [name for name, r in connection_results.items() if not r.healthy]
    #         # raise RuntimeError(f"STRICT_STARTUP enabled; failing services: {', '.join(failed)}")
    #     if not settings.API_KEY:
    #         logfire.warning("🔓 RAG_API_KEY is not set — /query is open to anyone. Set it in production.")

### app/main.py · original line 187

    #     q: str
    #     thread_id: Optional[str] = "default_user"

### app/main.py · original line 204

    #     except Exception as e:
    #         return {"error": f"Could not generate graph image: {e}"}

### app/main.py · original line 209

    # @rate_limit()

### app/main.py · original line 220

    #     thread_id = body.thread_id

### app/main.py · original line 222

    #     # set_request_id(request_id)

### app/main.py · original line 227

    #         # rail_fired, rail_response = guard(q)
    #         # if rail_fired:
    #             # GUARDRAILS_BLOCKS_TOTAL.labels(blocked="true").inc()
    #             # RAG_REQUESTS_TOTAL.labels(status="blocked").inc()
    #             # RAG_REQUEST_DURATION.observe(time.perf_counter() - start)
    #             # logfire.info("🛡️ Request blocked by guardrails", request_id=request_id, thread_id=thread_id)
    #             # return {
    #                 # "question": q,
    #                 # "answer": rail_response,
    #                 # "thought_process": ["Intent: Guardrails Fired", "Retrieval: Skipped"],
    #                 # "status": "Blocked by guardrails.",
    #                 # "sources": [],
    #             # }

### app/main.py · original line 241

    #         # GUARDRAILS_BLOCKS_TOTAL.labels(blocked="false").inc()
