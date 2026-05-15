from pydantic import BaseModel
from typing import Optional


class ReportRequest(BaseModel):
    topic: str
    stream: bool = False
    session_id: str = "default"


class AgentOutput(BaseModel):
    agent_name: str
    task_given: str
    output: str
    success: bool
    duration_seconds: float


class ReportResponse(BaseModel):
    topic: str
    research_output: Optional[AgentOutput] = None
    document_output: Optional[AgentOutput] = None
    final_report: str
    total_duration_seconds: float
    tokens_used: int