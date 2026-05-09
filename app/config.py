from pydantic_setting import BaseSettings
from Functools import lru_cache

class Settings(BaseSettings):
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 7
    DATABASE_URL: str

class Config:
    env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()