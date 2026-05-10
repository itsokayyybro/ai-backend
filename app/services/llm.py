from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from app.schemas.llm import GenerateRequest, GenerateResponse
from app.core.llm_client import get_llm
from app.config import get_settings

settings = get_settings()


async def generate_text(data: GenerateRequest) -> GenerateResponse:
    # Step 1 — Build the messages
    messages = [
        SystemMessage(content=data.system_prompt),
        HumanMessage(content=data.user_message),
    ]

    # Step 2 — Get configured LLM
    llm = get_llm(
        temperature=data.temperature,
        streaming=False,
    )

    # Step 3 — Call the LLM
    response = await llm.ainvoke(messages)

    # Step 4 — Extract token usage
    usage = response.usage_metadata

    # Step 5 — Return structured response
    return GenerateResponse(
        content=response.content,
        model=settings.LLM_MODEL,
        prompt_tokens=usage["input_tokens"],
        completion_tokens=usage["output_tokens"],
        total_tokens=usage["total_tokens"],
    )