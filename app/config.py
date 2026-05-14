from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str
    ENVIRONMENT: str = "development"
    
    # LLM Configuration
    LLM_MODEL: str = "llama-3.1-8b-instant"
    LLM_MAX_TOKENS: int = 1000
    GROQ_API_KEY: str
    
    # RAG Configuration
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    RETRIEVAL_K: int = 3
    
    TAVILY_API_KEY: str = ""
    
    AGENT_MODEL: str = "llama-3.3-70b-versatile"
    
    ANONYMIZED_TELEMETRY: bool = False

class Config:
    env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()