from langchain_groq import ChatGroq
from langchain_core.language_models import BaseChatModel
from app.config import get_settings

settings = get_settings()


def get_llm(temperature: float = 0.7, streaming: bool = False, model: str = None,) -> BaseChatModel:
    return ChatGroq(
        model=model or settings.LLM_MODEL,
        temperature=temperature,
        max_tokens=settings.LLM_MAX_TOKENS,
        groq_api_key=settings.GROQ_API_KEY,
        request_timeout=30,
    )