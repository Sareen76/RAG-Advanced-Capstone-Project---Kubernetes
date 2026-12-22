import os
from dotenv import load_dotenv


load_dotenv()

class Settings:
    # Before: the gateway hardcoded its own model. A single setting now controls all three calls.
    OPENAI_MODEL = os.getenv("OPENAI_MODEL") or "gpt-5-mini"
    redis_url = os.getenv("REDIS_URL") or None
    postgres_uri = os.getenv("POSTGRES_URI") or None
    API_KEY = os.getenv("RAG_API_KEY")
    RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    QDRANT_URL = os.getenv("QDRANT_CLUSTER_ENDPOINT")
    QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
    QDRANT_COLLECTION = "kubernetes_rag"
    
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = "lama-3.3-70b-versatile"
    GROQ_FALLBACK_API_KEY = os.getenv("GROQ_FALLBACK_API_KEY")
    
    JINA_API_KEY=os.getenv("JINA_API_KEY")

    # --- OBSERVABILITY ---
    # Before: LOGFIRE_TOKEN and LOGFIRE_BASE_URL were fixed at None, ignoring .env.
    LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN") or None
    LOGFIRE_BASE_URL = os.getenv("LOGFIRE_BASE_URL") or None  # e.g. https://logfire-eu.pydantic.dev for EU tokens
    
    # OPENAI API KEY
    OPENAI_API_KEY= os.getenv("OPENAI_API_KEY")
    
settings = Settings()