from pydantic import BaseModel
from typing import Optional


class AgentRequest(BaseModel):
    task: str
    tools: list[str] = ["web_search", "calculator", "rag_search"]
    max_iterations: int = 5
    stream: bool = False
    session_id: str = "default"


class AgentStep(BaseModel):
    thought: Optional[str] = None
    action: Optional[str] = None
    action_input: Optional[str] = None
    observation: Optional[str] = None


class AgentResponse(BaseModel):
    task: str
    steps: list[AgentStep]
    final_answer: str
    tokens_used: int
    duration_seconds: float
    
