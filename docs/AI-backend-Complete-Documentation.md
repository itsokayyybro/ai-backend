# TechEnd AI Backend — Complete System Documentation
### Full 8-Week Internship Roadmap | Om Shah

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Development Environment](#2-development-environment)
3. [System Architecture](#3-system-architecture)
4. [Week 1 — Secure Auth API (Asset #1)](#4-week-1--secure-auth-api-asset-1)
5. [Week 2 — LLM Service Wrapper (Asset #2)](#5-week-2--llm-service-wrapper-asset-2)
6. [Week 3 — Embeddings and Vector Store](#6-week-3--embeddings-and-vector-store)
7. [Week 4 — RAG Pipeline (Asset #3)](#7-week-4--rag-pipeline-asset-3)
8. [Production Hardening](#8-production-hardening)
9. [Testing](#9-testing)
10. [Week 5 — AI Agent (Asset #4)](#10-week-5--ai-agent-asset-4)
11. [Week 6 — Multi-Agent Report Pipeline (Asset #5)](#11-week-6--multi-agent-report-pipeline-asset-5)
12. [Week 7 — n8n Orchestration (Asset #6)](#12-week-7--n8n-orchestration-asset-6)
13. [Week 8 — Capstone](#13-week-8--capstone)
14. [Git Workflow](#14-git-workflow)
15. [Key Concepts Reference](#15-key-concepts-reference)
16. [Complete File Structure](#16-complete-file-structure)
17. [Environment Variables Reference](#17-environment-variables-reference)
18. [Dependencies Reference](#18-dependencies-reference)
19. [API Endpoints Reference](#19-api-endpoints-reference)

---

## 1. Project Overview

**Project Name:** TechEnd AI Backend
**Developer:** Om Shah
**Track:** AI Backend Engineer + Agent Systems Developer
**Duration:** 8 Weeks
**Version:** v1.0-capstone
**Stack:** Python, FastAPI, SQLAlchemy, LangChain, LangGraph, ChromaDB, Groq/Llama, Docker, n8n

### What This Project Is

A production-grade AI backend that TechEnd deploys for clients. One integrated FastAPI application with six AI capabilities:

```
/auth/*        → User authentication and JWT token management
/generate      → LLM text generation with streaming SSE
/documents/*   → Document ingestion, semantic search, RAG Q&A
/agent/*       → Autonomous AI agent with 5 tools
/report/*      → Multi-agent report pipeline (LangGraph)
```

Plus n8n orchestration workflows that sit above the API and automate everything.

### Business Value Per Asset

| Asset | Business Value |
|-------|---------------|
| Auth API | Saves 2 days of auth setup per client engagement |
| LLM Service | Generic AI microservice — swap model without touching code |
| RAG System | White-label document Q&A for any client |
| AI Agent | Customisable per client — swap tools, swap capability |
| Multi-Agent Pipeline | Flagship demo — closes client deals |
| n8n Workflows | Non-technical clients trigger AI without coding |

### Why One Project — Not Six

Real production AI backends are not separate projects per feature. They are one deployable unit with multiple capabilities. Every asset is a router inside the same FastAPI application, sharing auth, database, config, and infrastructure.

### Git Tags — Milestone History

```
v0.1-core-assets         → Weeks 1-4 core functionality
v0.2-production-hardened → Rate limiting, middleware, tests
v0.3-assets-complete     → Assets 1-3 fully spec-complete
v0.4-week5-complete      → Asset #4 AI Agent complete
v0.5-week6-complete      → Asset #5 Multi-Agent Pipeline complete
v0.6-week7-complete      → Asset #6 n8n Orchestration complete
v1.0-capstone            → Full system, all assets, production-ready
```

---

## 2. Development Environment

### Stack

```
Windows
└── WSL2 (Ubuntu)          — Linux development environment
    └── Docker Desktop      — Container runtime
        ├── api container   — FastAPI application
        ├── n8n container   — Workflow automation
        └── Volumes         — ChromaDB + n8n persistent storage
```

### Why This Setup

**WSL2** — Production servers run Linux. Developing on Linux means identical behavior in development and production.

**Docker** — Complete isolation. All dependencies live inside containers. Delete containers — your PC has nothing left behind. Reproducible builds on any machine.

### Docker Commands

```bash
docker compose up                   # start (no rebuild)
docker compose up --build           # rebuild image then start
docker compose down                 # stop and remove containers
docker compose logs api -f          # follow logs live
docker compose exec api bash        # shell inside container
docker compose exec api pytest tests/ -v  # run tests
```

### Environment Rules

```
Changed .py files only     → nothing, hot reload handles it
Changed .env only          → docker compose down && up (no --build)
Changed requirements.txt   → docker compose up --build
Added new Docker service   → docker compose up --build
```

---

## 3. System Architecture

### Layered Architecture

```
┌─────────────────────────────────────────────┐
│              CLIENT LAYER                    │
│   Browser  │  curl  │  n8n Webhook          │
└────────────────────┬────────────────────────┘
                     │ HTTP/HTTPS
┌────────────────────▼────────────────────────┐
│           ORCHESTRATION LAYER                │
│              n8n Workflows                   │
│  Agent on Demand │ Doc Q&A │ Scheduled       │
└────────────────────┬────────────────────────┘
                     │ HTTP
┌────────────────────▼────────────────────────┐
│              API LAYER (FastAPI)             │
│  /auth  /generate  /documents  /agent  /report│
│                                              │
│  Middleware: Rate Limiting, Logging, CORS    │
│  Auth: JWT, bcrypt, httpOnly cookies         │
└──────┬──────────┬──────────┬────────────────┘
       │          │          │
┌──────▼──┐ ┌────▼────┐ ┌───▼────────────────┐
│  LLM    │ │  RAG    │ │   AGENT LAYER       │
│ Groq/   │ │LangChain│ │ LangChain ReAct     │
│ Llama   │ │Embeddings│ │ LangGraph Pipeline  │
└──────┬──┘ └────┬────┘ └───┬────────────────┘
       │         │           │
┌──────▼─────────▼───────────▼────────────────┐
│              STORAGE LAYER                   │
│  SQLite (dev) / PostgreSQL (prod)            │
│  Users, Agent Logs, Audit Trail              │
│                                              │
│  ChromaDB Vector Store                       │
│  Document Embeddings, Semantic Index         │
└─────────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────┐
│           EXTERNAL SERVICES                  │
│  Groq API  │  Tavily Search  │  webhook.site │
└─────────────────────────────────────────────┘
```

### Code Layer Responsibilities

```
routers/     → HTTP only. Receive requests, return responses.
             → Does NOT know how JWT works or how DB queries work.

services/    → Business logic. What happens during registration, generation.
             → Does NOT know about HTTP.

core/        → Pure utilities. JWT, hashing, DB connection, tools.
             → No business logic. Just reusable tools.

schemas/     → Shape of data entering and leaving the API.
             → Input validation + output filtering.

models/      → Database table definitions.
             → Shape of data in storage.

agents/      → Specialist agent definitions.
             → Each file = one specialist with one job.
```

### Request Flow

```
HTTP Request
    ↓
Router — validates shape via Pydantic schema
    ↓
Dependency — checks auth, provides DB session
    ↓
Service — executes business logic
    ↓
Core utilities — hashing, JWT, DB, tools, LLM
    ↓
Response — filtered through response schema
    ↓
HTTP Response
```

---

## 4. Week 1 — Secure Auth API (Asset #1)

### The Problem Being Solved

The web is stateless. Servers forget you after every request. Authentication answers one question on every request: "Who is this person and are they allowed to do this?"

### Why JWT — Not Sessions

**Sessions:** Server stores your session in database. Every request requires a database lookup. At scale this is expensive. Multiple servers must share session storage.

**JWT:** You carry proof of who you are. Server gives you a cryptographically signed token at login. Every request sends the token. Server verifies it without touching the database.

### What a JWT Is

A JWT is a string with three parts separated by dots:

```
HEADER.PAYLOAD.SIGNATURE
```

- **Header** — algorithm used (HS256)
- **Payload** — data: user ID, email, expiry, token type. Base64 encoded — NOT encrypted.
- **Signature** — cryptographic proof. `HMAC-SHA256(header + payload, SECRET_KEY)`

**Never put passwords or sensitive data in JWT payload.**

### Two-Token System

```
Access Token  → 15 minutes. Sent on every API request.
               If stolen: attacker has 15 minutes maximum.
               Stored in JavaScript memory.

Refresh Token → 7 days. Only gets new access tokens.
               Never touches regular API routes.
               Stored in httpOnly cookie (JS cannot read it).
```

### Why httpOnly Cookie

XSS attack — malicious JavaScript reads localStorage and steals tokens. httpOnly cookies are invisible to JavaScript. The attack finds nothing.

Three cookie security flags:
```
HttpOnly   → JavaScript cannot read → blocks XSS
Secure     → HTTPS only → blocks network interception
SameSite   → same origin only → blocks CSRF
```

### Password Storage — bcrypt

bcrypt adds a random salt before hashing. Two users with the same password produce completely different hashes. Rainbow tables become useless. bcrypt is deliberately slow (cost factor 12) — making brute force attacks take years.

### Files Built

| File | Responsibility |
|------|---------------|
| `app/config.py` | Loads all settings from .env. Fails fast if missing. |
| `app/core/database.py` | Async engine, session factory, get_db dependency |
| `app/core/security.py` | hash_password, verify_password, create/verify JWT |
| `app/core/dependencies.py` | get_current_user — reusable auth dependency |
| `app/models/user.py` | User database table definition |
| `app/schemas/auth.py` | Request/response shapes with validation |
| `app/services/auth.py` | register_user, login_user, get_current_user |
| `app/routers/auth.py` | Five HTTP endpoints |

### Endpoints

```
POST /auth/register  → 201 Created, returns UserResponse
POST /auth/login     → 200 OK, access_token + refresh cookie
POST /auth/refresh   → 200 OK, new access_token from cookie
POST /auth/logout    → 200 OK, deletes refresh cookie
GET  /auth/me        → 200 OK, current user profile (protected)
```

### Security Details

- Same error for wrong email AND wrong password — prevents user enumeration
- `hashed_password` never appears in any API response
- `is_active` check on every protected route
- Environment-aware cookie: `secure=False` dev, `secure=True` prod

---

## 5. Week 2 — LLM Service Wrapper (Asset #2)

### What LangChain Is

LangChain is a unified interface to any LLM provider. Like SQLAlchemy for databases — write once, switch providers by changing one import line.

### Why Groq

- Free tier, no payment required
- Extremely fast inference (custom LPU hardware)
- Runs Llama 3 — open source
- Clean API

### Why Async Is Critical For LLMs

LLM calls take 5-30 seconds. Without async, your server freezes for every user during that time. With `await llm.ainvoke()`, the server handles other requests while waiting for the LLM.

### Streaming — SSE Format

```
data: FastAPI
data:  is
data:  modern
data: [DONE]
```

Each event starts with `data: ` and ends with `\n\n`. Client reads token by token as they arrive.

### Temperature

```
0.1  → factual, deterministic — use for RAG, agents
0.7  → balanced — use for general generation
1.0+ → creative — use for creative writing
```

### Files Built

| File | Responsibility |
|------|---------------|
| `app/core/llm_client.py` | get_llm() factory. ChatGroq configuration. |
| `app/schemas/llm.py` | GenerateRequest with validation, GenerateResponse |
| `app/services/llm.py` | generate_text(), generate_text_stream() |
| `app/routers/llm.py` | POST /generate — streaming and non-streaming |

### Endpoints

```
POST /generate
  stream: false → complete JSON with content + token counts
  stream: true  → SSE stream ending with [DONE]
```

---

## 6. Week 3 — Embeddings and Vector Store

### Why Keyword Search Fails

```
Document: "Late payments incur a 2% monthly fee"
Query:    "What happens if I don't pay on time?"
```

Zero shared words. Keyword search finds nothing. Meaning is identical.

### What Embeddings Are

A list of 384 numbers representing meaning:

```
"payment terms" → [0.2, 0.8, 0.1, 0.9, ...] (384 numbers)
"invoice dates" → [0.2, 0.7, 0.1, 0.8, ...] (similar)
"weather today" → [0.9, 0.1, 0.7, 0.2, ...] (different)
```

Proven similarity scores from this project:
```
Payment vs Invoice:  0.5156  ← similar meaning
Payment vs Weather:  0.0332  ← unrelated
Invoice vs Weather: -0.0580  ← opposite domains
```

### Why Chunks Not Whole Documents

- **Token limits** — embedding models cap at 512-8192 tokens
- **Vector dilution** — whole document vector averages everything, specific to nothing
- **Retrieval precision** — retrieve the payment paragraph, not the entire contract

**Chunking strategy:** 512 characters, 50 character overlap. Overlap prevents context loss at boundaries.

### Embedding Model — all-MiniLM-L6-v2

Runs locally inside the container. No API calls. Free forever. Private — documents never leave your server.

### Files Built

| File | Responsibility |
|------|---------------|
| `app/core/embeddings.py` | get_embedding_model() with lru_cache |
| `app/core/vectorstore.py` | ChromaDB persistent client |

---

## 7. Week 4 — RAG Pipeline (Asset #3)

### What RAG Is

Retrieval Augmented Generation. LLM answers from your documents, not from training memory.

```
Question → embed → find similar chunks → send to LLM → answer with citations
```

### Why RAG Beats Fine-tuning

Fine-tuning bakes knowledge into model weights permanently. Data changes → retrain. Expensive and slow.

RAG keeps model unchanged. New document → add to ChromaDB. Instantly available. Zero retraining.

### The RAG Prompt Structure

```
SYSTEM: "Answer only from the provided context.
         If not in context, say you don't know."

USER: "Context:
       [Source 1 - document.pdf]
       [content...]

       Question: What are the payment terms?"
```

`temperature=0.1` for RAG — factual precision over creativity.

### Files Built

| File | Responsibility |
|------|---------------|
| `app/services/document.py` | ingest, query, answer, stream, list, delete |
| `app/schemas/document.py` | DocumentResponse, QueryRequest, RAGResponse |
| `app/routers/document.py` | Five endpoints |

### Endpoints

```
POST /documents/upload   → ingest PDF, DOCX, TXT into ChromaDB
POST /documents/query    → semantic search, return chunks + scores
POST /documents/ask      → full RAG: retrieve → generate → cite
  stream: false → complete JSON with answer + sources + tokens
  stream: true  → SSE tokens, [SOURCES] event, [DONE]
GET  /documents/         → list all ingested documents
DELETE /documents/{id}   → remove document and its vectors
```

---

## 8. Production Hardening

### Rate Limiting

```
POST /auth/login     → 5 requests per minute per IP
POST /auth/register  → 3 requests per minute per IP
```

Returns HTTP 429 with `Retry-After` header on limit exceeded.

In tests: each request gets a unique UUID as its rate limit key. Limits never accumulate during test runs.

### Request Logging Middleware

Every request logged: method, path, status code, duration in ms, client IP.
`X-Process-Time` header added to every response.

### Standardised Error Responses

Every error returns the same shape:

```json
{
  "error": true,
  "code": "UNAUTHORIZED",
  "message": "Invalid email or password",
  "details": null
}
```

### 30 Second Timeout

LLM calls have `request_timeout=30`. Returns 504 if Groq doesn't respond in time.

### Environment-Aware Configuration

```
ENVIRONMENT=development → secure=False cookie, rate limit active
ENVIRONMENT=production  → secure=True cookie, strict SameSite
ENVIRONMENT=testing     → rate limiting bypassed via UUID keys
```

---

## 9. Testing

### Philosophy

Test business logic — not library behavior.

### Test Infrastructure

- **In-memory database** — `sqlite+aiosqlite:///:memory:` per test
- **Dependency override** — replaces real DB with test DB
- **Fresh database per test** — create all tables before, drop after
- **Rate limit bypass** — `TESTING = True` flag gives each request unique key

### Results

```
14 tests — 14 passing

TestRegister (5 tests):
  ✓ register_success
  ✓ register_duplicate_email
  ✓ register_invalid_email
  ✓ register_weak_password
  ✓ register_hides_password

TestLogin (5 tests):
  ✓ login_success
  ✓ login_sets_cookie
  ✓ login_wrong_password
  ✓ login_wrong_email
  ✓ login_same_error_for_wrong_email_and_password

TestProtectedRoutes (4 tests):
  ✓ me_with_valid_token
  ✓ me_without_token
  ✓ me_with_fake_token
  ✓ me_hides_sensitive_data
```

### Run Tests

```bash
docker compose exec api pytest tests/ -v
docker compose exec api pytest tests/test_auth.py::TestLogin -v
docker compose exec api pytest tests/ -v -x  # stop on first failure
```

---

## 10. Week 5 — AI Agent (Asset #4)

### The Mental Model Shift

RAG follows a fixed pipeline — retrieve → generate → return. Always the same steps.

An agent decides its own steps:

```
Thought  → what should I do next?
Action   → call a tool
Observation → what did the tool return?
Thought  → what does this mean? what next?
Action   → call another tool or finish
```

This is the **ReAct pattern** — Reasoning + Acting.

### Why A Separate Model For Agents

```
llama-3.1-8b-instant     → fast, cheap → generation, streaming
llama-3.3-70b-versatile  → capable, follows ReAct format → agents
```

Small models get stuck in reasoning loops. 70b models correctly transition to "Final Answer" after getting enough information.

### Five Tools

| Tool | Purpose | Implementation |
|------|---------|----------------|
| calculator | Mathematical expressions | numexpr (safe, no eval()) |
| web_search | Live web data | Tavily API |
| rag_search | Internal documents | ChromaDB via new event loop per thread |
| python_repl | Execute Python code | exec() with stdout capture |
| file_reader | Read files | Path-safe file access, 5000 char limit |

### Memory — ConversationBufferWindowMemory

Last 5 exchanges retained per `session_id`. Agent answers from memory without tool calls when information is already known.

```python
# First call — stores in memory
{"task": "My name is Om", "session_id": "session-1"}

# Second call — retrieves from memory, zero tool calls
{"task": "What is my name?", "session_id": "session-1"}
# → "Your name is Om." (0 steps, 0.38 seconds)
```

### Audit Log

Every agent run logged to `agent_logs` table:
- task, tools_used, steps_count, final_answer, duration, tokens_used, created_at

### Files Built

| File | Responsibility |
|------|---------------|
| `app/core/tools.py` | Tool definitions and AVAILABLE_TOOLS registry |
| `app/services/agent.py` | run_agent(), run_agent_stream(), log_agent_run() |
| `app/schemas/agent.py` | AgentRequest, AgentResponse, AgentStep |
| `app/models/agent_log.py` | AgentLog database table |
| `app/routers/agent.py` | POST /agent/run, GET /agent/logs |

### Endpoints

```
POST /agent/run
  stream: false → steps + final_answer + tokens + duration
  stream: true  → SSE: thought/action/observation events + done

GET  /agent/logs → last 20 agent runs with full audit data
```

---

## 11. Week 6 — Multi-Agent Report Pipeline (Asset #5)

### The Supervisor Pattern

One orchestrator coordinates multiple specialist agents:

```
Orchestrator
    ├── ResearchAgent → web search + RAG
    └── WriterAgent   → structured report synthesis
```

Orchestrator decides which runs first, passes outputs between agents, handles failures.

### Why LangGraph

LangGraph provides declarative, graph-based multi-agent pipelines:

```python
graph = StateGraph(ReportState)
graph.add_node("researcher", research_node)
graph.add_node("writer", writer_node)
graph.set_entry_point("researcher")
graph.add_edge("researcher", "writer")
graph.add_edge("writer", END)
pipeline = graph.compile()
```

Adding a third agent = one `add_node` + one `add_edge`. State passes automatically.

### Shared State

```python
class ReportState(TypedDict):
    topic: str
    depth: str
    format: str
    findings: str
    sources: list
    title: str
    summary: str
    sections: list
```

State travels through every node automatically. Each node reads what it needs and writes what it produces.

### Report Output Structure

```json
{
  "title": "Compelling report title",
  "summary": "2-3 sentence executive summary",
  "sections": [
    {"heading": "Section Title", "content": "150+ words"}
  ],
  "sources": [
    {"title": "Source", "url": "https://...", "relevance": "why"}
  ],
  "word_count": 801,
  "depth": "brief",
  "format": "markdown"
}
```

### Files Built

| File | Responsibility |
|------|---------------|
| `app/services/agents/researcher_agent.py` | Web + RAG search + source extraction |
| `app/services/agents/writer_agent.py` | Structured JSON report generation |
| `app/services/orchestrator.py` | LangGraph pipeline, streaming coordinator |
| `app/schemas/report.py` | ReportRequest, ReportResponse, ReportSection |
| `app/routers/report.py` | POST /report/generate |

### Endpoints

```
POST /report/generate
  Body: { topic, depth (brief|detailed), format (markdown|html), stream }
  stream: false → complete ReportResponse JSON
  stream: true  → SSE: agent status → writer tokens → sources → done
```

---

## 12. Week 7 — n8n Orchestration (Asset #6)

### What n8n Is

Visual workflow automation. Connect services by dragging nodes. No code required for the client.

```
Your FastAPI = the brain
n8n = the nervous system that decides when and how to trigger it
```

### Why n8n Over Pure Python

Building scheduling, email, retry logic, and workflow management in Python takes weeks and produces brittle code. n8n does it in minutes with drag-and-drop. Changing output from email to Slack = delete one node, add another.

### Three Workflows Built

**Workflow 1 — Agent on Demand**
```
Webhook (POST /agent-run)
    ↓ Pre-process + validate input (Code node)
    ↓ Login to FastAPI → get token
    ↓ Run AI Agent → get result
    ↓ (success) → Respond to Webhook
    ↓ (failure) → Report Failure to webhook.site
```

**Workflow 2 — Document Q&A**
```
Webhook (POST /doc-ask)
    ↓ Login to FastAPI
    ↓ POST /documents/ask
    ↓ Respond to Webhook
```

**Workflow 3 — Scheduled Report**
```
Schedule Trigger (daily at configured time)
    ↓ Login to FastAPI
    ↓ POST /report/generate
    ↓ POST to webhook.site (notification)
```

### Key n8n Concepts

**Inside Docker:** n8n calls FastAPI using `http://api:8000` — not `localhost`. Docker services communicate by service name.

**Dynamic token:** `Bearer {{ $('Login to FastAPI').item.json.access_token }}` — expression reads token from previous node at runtime.

**Success/Failure branches:** Every webhook workflow has two output paths — success and error. Different behavior per outcome.

**Activate vs Test:** Test mode needs manual trigger in UI. Active mode fires automatically on schedule or webhook hit.

### Deliverables

- Three workflow `.json` files (importable by any n8n instance)
- `n8n-workflows/README.md` with setup instructions for client handoff

---

## 13. Week 8 — Capstone

### Docker Multi-Stage Build

```dockerfile
FROM python:3.12-slim AS base
# Install dependencies once — shared by all stages

FROM base AS development
# Hot reload, single worker — for local development

FROM base AS production
# 2 workers, non-root user, no reload — for cloud deployment
```

`docker-compose.yml` uses `target: development` locally.
Railway deployment uses `target: production`.

### Production vs Development Differences

| Feature | Development | Production |
|---------|------------|------------|
| Workers | 1 | 2 |
| Hot reload | Yes | No |
| User | root | appuser (non-root) |
| DATABASE_URL | SQLite | PostgreSQL (Railway injects) |
| ENVIRONMENT | development | production |
| Cookie secure | False | True |

### PostgreSQL Readiness

The system is PostgreSQL-ready via URL swap:

```
Local .env:      DATABASE_URL=sqlite+aiosqlite:///./auth.db
Railway env:     DATABASE_URL=postgresql+asyncpg://...  (auto-injected)
```

SQLAlchemy handles both through the URL. Zero code changes needed. `pool_pre_ping=True` ensures connection resilience.

### OpenAPI Documentation

Available at `http://localhost:8000/docs`:
- App description covering all 6 assets
- Request examples on every schema
- Route summaries and descriptions
- Interactive "Try it out" for every endpoint

---

## 14. Git Workflow

### Branch Strategy

```
main                    → always stable, always deployable
feature/xyz             → short-lived, one feature, merged and deleted
```

### Commit Convention

```
feat(scope):     new feature
fix(scope):      bug fix
test(scope):     adding tests
refactor(scope): restructuring without behavior change
docs(scope):     documentation
```

### Feature Lifecycle

```bash
git checkout main
git checkout -b feature/what-im-building
# work, commit atomically
git checkout main
git merge feature/what-im-building --no-ff
git branch -d feature/what-im-building
git push origin --delete feature/what-im-building
```

### Tags

```bash
git tag -a v1.0-capstone -m "description"
git push origin --tags
```

Tags are permanent. Branches are temporary. Tags for milestones, branches for features.

---

## 15. Key Concepts Reference

### Async — Why It Matters

FastAPI runs on a single event loop. Without async, one LLM call (15 seconds) freezes the entire server. With async, the server handles other requests while waiting.

```python
# Wrong — blocks the event loop
response = llm.invoke(messages)

# Correct — non-blocking
response = await llm.ainvoke(messages)
```

### Dependency Injection

Define once, use everywhere:

```python
async def get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)):
    # verify token, return user

@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
```

### lru_cache Pattern

```python
@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

Run once at startup, cache forever. Used for settings, embedding model, vector store. Changing `.env` requires container restart because settings are cached in memory.

### Fail Fast

Required config with no default → app refuses to start:
```
pydantic_core.ValidationError: SECRET_KEY field required
```

Better to crash at startup than fail silently during user requests.

### RAG vs Fine-tuning vs Pre-training

```
Pre-training  → train model from scratch on billions of docs
               costs millions, takes months, requires GPUs

Fine-tuning   → train existing model on your specific data
               costs thousands, takes days, requires GPUs

RAG           → use existing model + retrieve your documents at runtime
               costs almost nothing, works instantly, runs on CPU
               data changes → add to vector store → immediately available
```

---

## 16. Complete File Structure

```
techend-ai-backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, middleware, routers, lifespan
│   ├── config.py            # All settings from .env via Pydantic BaseSettings
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database.py      # Async SQLAlchemy engine, session, Base
│   │   ├── dependencies.py  # get_current_user — reusable auth dependency
│   │   ├── embeddings.py    # HuggingFace embedding model (local, cached)
│   │   ├── errors.py        # Standardised error response format
│   │   ├── llm_client.py    # get_llm() factory — ChatGroq configuration
│   │   ├── middleware.py    # Request logging, X-Process-Time header
│   │   ├── rate_limiter.py  # slowapi limiter, rate limit exceeded handler
│   │   ├── security.py      # hash_password, verify_password, JWT operations
│   │   ├── tools.py         # Agent tool definitions and AVAILABLE_TOOLS registry
│   │   └── vectorstore.py   # ChromaDB persistent client
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py          # User table — email, username, hashed_password
│   │   └── agent_log.py     # AgentLog table — audit trail for agent runs
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py          # /auth/* endpoints
│   │   ├── document.py      # /documents/* endpoints
│   │   ├── llm.py           # /generate endpoint
│   │   ├── agent.py         # /agent/* endpoints
│   │   └── report.py        # /report/* endpoints
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py          # UserRegister, UserLogin, TokenResponse, UserResponse
│   │   ├── document.py      # DocumentResponse, QueryRequest, RAGResponse
│   │   ├── llm.py           # GenerateRequest, GenerateResponse
│   │   ├── agent.py         # AgentRequest, AgentResponse, AgentStep
│   │   └── report.py        # ReportRequest, ReportResponse, ReportSection
│   │
│   └── services/
│       ├── __init__.py
│       ├── auth.py          # register_user, login_user, get_current_user
│       ├── document.py      # ingest, query, answer, stream, list, delete
│       ├── llm.py           # generate_text, generate_text_stream
│       ├── agent.py         # run_agent, run_agent_stream, log_agent_run
│       ├── orchestrator.py  # LangGraph pipeline, run_pipeline, stream
│       └── agents/
│           ├── __init__.py
│           ├── researcher_agent.py  # Web search + RAG + source extraction
│           └── writer_agent.py      # Structured JSON report generation
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Test DB, client fixture, auth fixtures, rate limit bypass
│   └── test_auth.py         # 14 tests for Asset #1
│
├── n8n-workflows/
│   ├── README.md            # Client integration guide
│   ├── Agent_on_Demand.json # Workflow 1 export
│   ├── Document_QA.json     # Workflow 2 export
│   └── Scheduled_Report.json # Workflow 3 export
│
├── docs/
│   └── TechEnd_AI_Backend_Complete_Documentation.md
│
├── .env                     # Real secrets — never commit
├── .env.example             # Placeholder values — commit this
├── .gitignore               # .env, __pycache__, *.db, chroma_db
├── docker-compose.yml       # api + n8n services, volumes
├── Dockerfile               # Multi-stage: base, development, production
├── pytest.ini               # asyncio_mode = auto
├── requests.http            # REST client test file
├── curl_commands_reference.sh    # Complete curl reference
├── terminal_commands_reference.sh # Complete terminal reference
└── requirements.txt         # Pinned dependencies
```

---

## 17. Environment Variables Reference

```env
# ── Auth ──────────────────────────────────────────────
SECRET_KEY=minimum-32-character-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── Database ───────────────────────────────────────────
DATABASE_URL=sqlite+aiosqlite:///./auth.db
# Production: postgresql+asyncpg://user:pass@host:5432/db

# ── Environment ────────────────────────────────────────
ENVIRONMENT=development
# Options: development | production | testing

# ── LLM ───────────────────────────────────────────────
LLM_MODEL=llama-3.1-8b-instant
LLM_MAX_TOKENS=1000
GROQ_API_KEY=your-groq-api-key

# ── Agent ──────────────────────────────────────────────
AGENT_MODEL=llama-3.3-70b-versatile
TAVILY_API_KEY=your-tavily-api-key

# ── RAG ───────────────────────────────────────────────
CHUNK_SIZE=512
CHUNK_OVERLAP=50
RETRIEVAL_K=3

# ── Misc ──────────────────────────────────────────────
ANONYMIZED_TELEMETRY=False
```

---

## 18. Dependencies Reference

```
# ── Web Framework ──────────────────────────────────────
fastapi==0.115.0          Web framework
uvicorn==0.30.6           ASGI server

# ── Auth & Security ────────────────────────────────────
python-jose[cryptography]==3.3.0   JWT creation and verification
passlib[bcrypt]==1.7.4             Password hashing
bcrypt==3.2.2                      Pinned for passlib compatibility
slowapi==0.1.9                     Rate limiting

# ── Database ───────────────────────────────────────────
sqlalchemy==2.0.36                 Async ORM
aiosqlite==0.20.0                  Async SQLite driver
asyncpg==0.30.0                    Async PostgreSQL driver (production)

# ── Validation & Config ────────────────────────────────
pydantic[email]==2.9.2             Data validation
pydantic-settings==2.6.1           Settings from environment
python-dotenv==1.0.1               .env file loading
python-multipart==0.0.12           File upload support

# ── LLM & AI ───────────────────────────────────────────
langchain==0.3.7                   LLM framework
langchain-groq==0.2.1              Groq provider
langchain-core==0.3.15+            Core LangChain interfaces
langgraph==0.2.56                  Multi-agent graph pipelines
tavily-python==0.5.0               Web search for agents
numexpr==2.10.1                    Safe math expression evaluation

# ── Embeddings & Vector Store ──────────────────────────
chromadb==0.5.23                   Vector database
langchain-chroma==0.1.4            LangChain ChromaDB integration
langchain-huggingface==0.1.2       HuggingFace embeddings
sentence-transformers==3.3.1       all-MiniLM-L6-v2 model

# ── Document Processing ────────────────────────────────
pypdf==5.1.0                       PDF text extraction
python-docx==1.1.2                 DOCX support
docx2txt==0.8                      DOCX text for LangChain
tiktoken==0.8.0                    Token counting

# ── HTTP & Testing ─────────────────────────────────────
httpx==0.28.1                      Async HTTP client
pytest==8.3.3                      Test framework
pytest-asyncio==0.24.0             Async test support
```

---

## 19. API Endpoints Reference

### Auth — /auth

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /auth/register | None | Create account |
| POST | /auth/login | None | Get access token + refresh cookie |
| POST | /auth/refresh | Cookie | New access token from refresh cookie |
| POST | /auth/logout | None | Delete refresh cookie |
| GET | /auth/me | Bearer | Current user profile |

### LLM — /generate

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /generate | Bearer | Generate text, streaming or complete |

### Documents — /documents

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /documents/upload | Bearer | Ingest PDF/DOCX/TXT |
| POST | /documents/query | Bearer | Semantic search |
| POST | /documents/ask | Bearer | RAG Q&A with citations |
| GET | /documents/ | Bearer | List all documents |
| DELETE | /documents/{id} | Bearer | Remove document + vectors |

### Agent — /agent

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /agent/run | Bearer | Run AI agent with tools |
| GET | /agent/logs | Bearer | Last 20 agent audit logs |

### Report — /report

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /report/generate | Bearer | Multi-agent report pipeline |

### System

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | /health | None | Server health check |
| GET | /docs | None | OpenAPI documentation |
| GET | /redoc | None | ReDoc documentation |

---

## Quick Start Guide

```bash
# 1. Clone and setup
git clone https://github.com/yourusername/techend-ai-backend
cd techend-ai-backend
cp .env.example .env
# Edit .env with your API keys

# 2. Start everything
docker compose up --build

# 3. Open API docs
# http://localhost:8000/docs

# 4. Open n8n workflows
# http://localhost:5678

# 5. Register and test
curl -s -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","username":"yourname","password":"Pass123"}' \
  | python3 -m json.tool

# 6. Run tests
docker compose exec api pytest tests/ -v
```

---

*TechEnd Software — Om Shah | 8-Week AI Backend Engineering Internship*
*Built with FastAPI, LangChain, LangGraph, ChromaDB, Groq, and n8n*
*v1.0-capstone — All 6 assets complete*