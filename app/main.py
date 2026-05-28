from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.database import engine, Base
from app.core.rate_limiter import limiter, rate_limit_exceeded_handler
from app.routers import auth, llm, document, agent
from app.config import get_settings
from app.core.middleware import RequestLoggingMiddleware
from fastapi.exceptions import RequestValidationError
from app.core.errors import http_exception_handler, validation_exception_handler
import os
from app.models import user, agent_log  # ← add agent_log
from app.routers import auth, llm, document, agent, report

os.environ["ANONYMIZED_TELEMETRY"] = "False"


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="TechEnd AI Backend",
    version="1.0.0",
    description="""
## TechEnd AI Product Backend

A production-grade AI backend integrating authentication, LLM generation, 
RAG document Q&A, autonomous agents, and multi-agent report pipelines.

### Assets
- **Asset #1** — Secure Auth API with JWT tokens
- **Asset #2** — LLM Service with streaming SSE
- **Asset #3** — Document Q&A RAG System  
- **Asset #4** — Configurable AI Agent with 5 tools
- **Asset #5** — Multi-Agent Report Pipeline (LangGraph)
- **Asset #6** — n8n Orchestration Workflows

### Authentication
All endpoints except `/auth/register` and `/auth/login` require a Bearer token.
Get your token from `POST /auth/login`.
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(RequestLoggingMiddleware)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(llm.router)
app.include_router(document.router)
app.include_router(agent.router)
app.include_router(report.router)

@app.get("/health")
async def health():
    return {"status": "healthy"}