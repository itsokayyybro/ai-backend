from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from app.schemas.llm import GenerateRequest, GenerateResponse
from app.core.llm_client import get_llm
from app.config import get_settings
from fastapi import HTTPException, status
import openai

settings = get_settings()


async def generate_text(data: GenerateRequest) -> GenerateResponse:
    messages = [
        SystemMessage(content=data.system_prompt),
        HumanMessage(content=data.user_message),
    ]

    llm = get_llm(
        temperature=data.temperature,
        streaming=False,
    )

    try:
        response = await llm.ainvoke(messages)
    except openai.RateLimitError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="OpenAI rate limit reached. Please try again later."
        )
    except openai.AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI service configuration error."
        )
    except openai.APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI service timed out. Please try again."
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI service temporarily unavailable."
        )

    usage = response.usage_metadata

    return GenerateResponse(
        content=response.content,
        model=settings.LLM_MODEL,
        prompt_tokens=usage["input_tokens"],
        completion_tokens=usage["output_tokens"],
        total_tokens=usage["total_tokens"],
    )