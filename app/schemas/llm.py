from pydantic import BaseModel, field_validator
from typing import Optional


class GenerateRequest(BaseModel):
    system_prompt: Optional[str] = "You are a helpful assistant."
    user_message: str
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1000
    stream: Optional[bool] = False
    model: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "system_prompt": "You are a helpful AI assistant.",
                "user_message": "Explain what FastAPI is in one sentence.",
                "temperature": 0.7,
                "max_tokens": 500,
                "stream": False
            }
        }
    }

    @field_validator("temperature")
    @classmethod
    def temperature_valid(cls, v: float) -> float:
        if v < 0.0 or v > 2.0:
            raise ValueError("Temperature must be between 0.0 and 2.0")
        return v

    @field_validator("max_tokens")
    @classmethod
    def max_tokens_valid(cls, v: int) -> int:
        if v < 1 or v > 4000:
            raise ValueError("max_tokens must be between 1 and 4000")
        return v

    @field_validator("user_message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("user_message cannot be empty")
        return v.strip()


class GenerateResponse(BaseModel):
    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int