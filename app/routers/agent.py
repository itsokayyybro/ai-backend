from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.agent import AgentRequest, AgentResponse
from app.services.agent import run_agent, run_agent_stream
from app.core.dependencies import get_current_user
from app.models.user import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.agent_log import AgentLog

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

@router.get("/logs")
async def get_agent_logs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(AgentLog).order_by(AgentLog.created_at.desc()).limit(20)
    )
    logs = result.scalars().all()
    return [
        {
            "id": log.id,
            "task": log.task,
            "tools_used": log.tools_used.split(","),
            "steps_count": log.steps_count,
            "final_answer": log.final_answer,
            "duration_seconds": log.duration_seconds,
            "created_at": str(log.created_at),
        }
        for log in logs
    ]