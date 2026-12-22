from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI, OpenAI

from app.config import settings


# Before: MODEL_NAME = "gpt-6-luna". Read OPENAI_MODEL with a GPT-5-mini default.
MODEL_NAME = settings.OPENAI_MODEL


# Direct OpenAI client
openai_client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url="https://api.openai.com/v1",
)


def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    """Returns a direct OpenAI-backed LangChain client."""
    return ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url="https://api.openai.com/v1",
        model=MODEL_NAME,
    )


def get_async_openai_client(feature: str = "rag") -> AsyncOpenAI:
    """Returns a direct async OpenAI client."""
    return AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url="https://api.openai.com/v1",
    )
