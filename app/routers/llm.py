from fastapi import APIRouter, Depends
from app.schemas.llm import GenerateRequest, GenerateResponse
from app.services.llm import generate_text
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/generate", tags=["LLM"])


@router.post("", response_model=GenerateResponse)
async def generate(
    data: GenerateRequest,
    current_user: User = Depends(get_current_user)
):
    return await generate_text(data)