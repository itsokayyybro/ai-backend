#!/bin/bash
# ============================================================
# TechEnd AI Backend — Complete curl Commands Reference
# ============================================================
# Usage: Copy individual commands as needed
# Replace YOUR_TOKEN with actual access token from login
# Base URL: http://localhost:8000
# ============================================================

BASE_URL="http://localhost:8000"
TOKEN="YOUR_ACCESS_TOKEN_HERE"

# ============================================================
# HEALTH CHECK
# ============================================================

# Check if server is running
curl -s $BASE_URL/health | python3 -m json.tool


# ============================================================
# AUTH — REGISTER
# ============================================================

# Register a new user
curl -s -X POST $BASE_URL/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "username": "omshah",
    "password": "SecurePass1"
  }' | python3 -m json.tool

# Register — duplicate email (expect 400)
curl -s -X POST $BASE_URL/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "username": "different",
    "password": "SecurePass1"
  }' | python3 -m json.tool

# Register — invalid email (expect 422)
curl -s -X POST $BASE_URL/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "notanemail",
    "username": "omshah",
    "password": "SecurePass1"
  }' | python3 -m json.tool

# Register — weak password (expect 422)
curl -s -X POST $BASE_URL/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "username": "omshah",
    "password": "weak"
  }' | python3 -m json.tool


# ============================================================
# AUTH — LOGIN
# ============================================================

# Login and save refresh token cookie
curl -s -X POST $BASE_URL/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "password": "SecurePass1"
  }' \
  -c cookies.txt | python3 -m json.tool

# Login — show full headers (see set-cookie)
curl -X POST $BASE_URL/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "password": "SecurePass1"
  }' \
  -c cookies.txt \
  -v 2>&1 | grep -E "(set-cookie|access_token|< HTTP)"

# Login — wrong password (expect 401)
curl -s -X POST $BASE_URL/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "om@techend.com",
    "password": "WrongPass1"
  }' | python3 -m json.tool

# Login — rate limit test (run 6 times, 6th should return 429)
for i in {1..6}; do
  echo "--- Request $i ---"
  curl -s -X POST $BASE_URL/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"om@techend.com","password":"SecurePass1"}' \
    | python3 -m json.tool
done


# ============================================================
# AUTH — TOKEN REFRESH
# ============================================================

# Refresh access token using saved cookie
curl -s -X POST $BASE_URL/auth/refresh \
  -b cookies.txt | python3 -m json.tool

# Refresh — no cookie (expect 401)
curl -s -X POST $BASE_URL/auth/refresh | python3 -m json.tool


# ============================================================
# AUTH — PROTECTED ROUTES
# ============================================================

# Get current user profile
curl -s $BASE_URL/auth/me \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool

# Get current user — no token (expect 401)
curl -s $BASE_URL/auth/me | python3 -m json.tool

# Get current user — fake token (expect 401)
curl -s $BASE_URL/auth/me \
  -H "Authorization: Bearer faketoken123" \
  | python3 -m json.tool


# ============================================================
# AUTH — LOGOUT
# ============================================================

# Logout (clears refresh token cookie)
curl -s -X POST $BASE_URL/auth/logout \
  -b cookies.txt | python3 -m json.tool


# ============================================================
# LLM GENERATION — NON-STREAMING
# ============================================================

# Generate text — complete response
curl -s -X POST $BASE_URL/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "system_prompt": "You are a helpful assistant.",
    "user_message": "What is FastAPI in one sentence?",
    "temperature": 0.7,
    "max_tokens": 500,
    "stream": false
  }' | python3 -m json.tool

# Generate text — custom model
curl -s -X POST $BASE_URL/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "system_prompt": "You are a coding expert.",
    "user_message": "Explain async/await in Python.",
    "temperature": 0.3,
    "max_tokens": 800,
    "stream": false,
    "model": "llama-3.1-8b-instant"
  }' | python3 -m json.tool

# Generate text — no token (expect 401)
curl -s -X POST $BASE_URL/generate \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "Hello",
    "stream": false
  }' | python3 -m json.tool


# ============================================================
# LLM GENERATION — STREAMING
# ============================================================

# Generate text — SSE streaming (tokens arrive live)
curl -X POST $BASE_URL/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "system_prompt": "You are a helpful assistant.",
    "user_message": "Explain what an API is in simple terms.",
    "temperature": 0.7,
    "stream": true
  }' \
  --no-buffer


# ============================================================
# DOCUMENTS — UPLOAD
# ============================================================

# Create a test document first
echo "Payment terms are due within 30 days of invoice date.
Late payments incur a 2% monthly fee.
All invoices must be settled before next service delivery.
TechEnd monthly retainer starts at 5000 USD." > test_doc.txt

# Upload TXT file
curl -s -X POST $BASE_URL/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test_doc.txt" \
  | python3 -m json.tool

# Upload PDF file
curl -s -X POST $BASE_URL/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@your_document.pdf" \
  | python3 -m json.tool

# Upload DOCX file
curl -s -X POST $BASE_URL/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@your_document.docx" \
  | python3 -m json.tool

# Upload — unsupported type (expect 400)
curl -s -X POST $BASE_URL/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@image.png" \
  | python3 -m json.tool


# ============================================================
# DOCUMENTS — LIST AND DELETE
# ============================================================

# List all uploaded documents
curl -s $BASE_URL/documents/ \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool

# Delete a document by ID
curl -s -X DELETE $BASE_URL/documents/YOUR_DOC_ID_HERE \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool


# ============================================================
# DOCUMENTS — SEMANTIC SEARCH
# ============================================================

# Search documents by meaning
curl -s -X POST $BASE_URL/documents/query \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "what happens with late payments?",
    "k": 3
  }' | python3 -m json.tool

# Search with streaming flag (returns chunks only, no LLM)
curl -s -X POST $BASE_URL/documents/query \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "payment terms",
    "k": 2,
    "stream": false
  }' | python3 -m json.tool


# ============================================================
# DOCUMENTS — RAG Q&A
# ============================================================

# Ask a question — non-streaming complete response
curl -s -X POST $BASE_URL/documents/ask \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "what happens with late payments?",
    "k": 3,
    "stream": false
  }' | python3 -m json.tool

# Ask a question — SSE streaming response
curl -X POST $BASE_URL/documents/ask \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "what are the payment terms?",
    "k": 3,
    "stream": true
  }' \
  --no-buffer


# ============================================================
# AGENT — RUN (NON-STREAMING)
# ============================================================

# Calculator only
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "What is 25 multiplied by 48? Then add 100.",
    "tools": ["calculator"],
    "max_iterations": 5,
    "stream": false
  }' | python3 -m json.tool

# Web search only
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "What is the latest news about artificial intelligence?",
    "tools": ["web_search"],
    "max_iterations": 5,
    "stream": false
  }' | python3 -m json.tool

# RAG search only
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "What does our documentation say about payment terms?",
    "tools": ["rag_search"],
    "max_iterations": 5,
    "stream": false
  }' | python3 -m json.tool

# Python REPL
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Generate a list of squares from 1 to 10 and print them.",
    "tools": ["python_repl"],
    "max_iterations": 3,
    "stream": false
  }' | python3 -m json.tool

# All tools combined
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Search our documents for TechEnd pricing, search web for AI consulting rates, calculate the difference.",
    "tools": ["rag_search", "web_search", "calculator"],
    "max_iterations": 8,
    "stream": false
  }' | python3 -m json.tool


# ============================================================
# AGENT — RUN (STREAMING)
# ============================================================

# Agent with streaming — watch thoughts arrive live
curl -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "What is 15 percent of 5000?",
    "tools": ["calculator"],
    "max_iterations": 5,
    "stream": true
  }' \
  --no-buffer


# ============================================================
# AGENT — MEMORY (SESSION-BASED)
# ============================================================

# First call — store information in session memory
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Remember that my name is Om and I work at TechEnd.",
    "tools": ["calculator"],
    "session_id": "my-session-1",
    "max_iterations": 3,
    "stream": false
  }' | python3 -m json.tool

# Second call — retrieve from memory (same session_id)
curl -s -X POST $BASE_URL/agent/run \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "What is my name and where do I work?",
    "tools": ["calculator"],
    "session_id": "my-session-1",
    "max_iterations": 3,
    "stream": false
  }' | python3 -m json.tool


# ============================================================
# AGENT — AUDIT LOGS
# ============================================================

# Get last 20 agent runs
curl -s $BASE_URL/agent/logs \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool


# ============================================================
# DATABASE — VIEW AND MANAGE
# ============================================================

# View all tables
# docker compose exec api sqlite3 auth.db ".tables"

# View all users
# docker compose exec api sqlite3 auth.db "SELECT id, email, username, created_at FROM users;"

# View agent logs
# docker compose exec api sqlite3 auth.db "SELECT id, task, tools_used, duration_seconds FROM agent_logs;"

# Delete all users
# docker compose exec api sqlite3 auth.db "DELETE FROM users;"

# Delete all agent logs
# docker compose exec api sqlite3 auth.db "DELETE FROM agent_logs;"

# Full database reset
# docker compose down && rm auth.db && docker compose up

# Delete ChromaDB vectors (all uploaded documents)
# docker compose down
# docker volume rm techend-ai-backend_chroma_data
# docker compose up


# ============================================================
# TESTING
# ============================================================

# Run all tests
# docker compose exec api pytest tests/ -v

# Run specific test file
# docker compose exec api pytest tests/test_auth.py -v

# Run specific test class
# docker compose exec api pytest tests/test_auth.py::TestLogin -v

# Run specific test
# docker compose exec api pytest tests/test_auth.py::TestLogin::test_login_success -v


# ============================================================
# DOCKER — COMMON COMMANDS
# ============================================================

# Start everything
# docker compose up

# Start and rebuild (after requirements.txt changes)
# docker compose up --build

# Stop everything
# docker compose down

# View logs
# docker compose logs api

# Follow logs live
# docker compose logs api -f

# Open shell inside container
# docker compose exec api bash

# Run Python inside container
# docker compose exec api python3 -c "print('hello')"