from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.llm import GenerateRequest, GenerateResponse
from app.services.llm import generate_text, generate_text_stream
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/generate", tags=["LLM"])


@router.post("", response_model=None)
async def generate(
    data: GenerateRequest,
    current_user: User = Depends(get_current_user)
):
    if data.stream:
        return StreamingResponse(
            generate_text_stream(data),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    return await generate_text(data)