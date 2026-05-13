from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.agent import AgentRequest, AgentResponse
from app.services.agent import run_agent, run_agent_stream
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/agent", tags=["Agent"])


@router.post("/run", response_model=None)
async def run(
    data: AgentRequest,
    current_user: User = Depends(get_current_user)
):
    if data.stream:
        return StreamingResponse(
            run_agent_stream(data),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    return await run_agent(data)