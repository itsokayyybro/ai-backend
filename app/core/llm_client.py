from langchain_openai import ChatOpenAI
from app.config import get_settings

settings = get_settings()


def get_llm(
    temperature: float = 0.7,
    streaming: bool = False,
) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        temperature=temperature,
        max_tokens=settings.LLM_MAX_TOKENS,
        streaming=streaming,
        openai_api_key=settings.OPENAI_API_KEY,
    )