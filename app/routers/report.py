# app/routers/report.py
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.report import ReportRequest, ReportResponse
from app.services.orchestrator import run_pipeline, run_pipeline_stream
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/report", tags=["Multi-Agent Report"])


@router.post("/generate", response_model=None)
async def generate_report(
    data: ReportRequest,
    current_user: User = Depends(get_current_user)
):
    if data.stream:
        return StreamingResponse(
            run_pipeline_stream(data),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    return await run_pipeline(data)