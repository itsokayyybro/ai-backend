#!/bin/bash
# ============================================================
# TechEnd AI Backend — Complete Terminal Commands Reference
# ============================================================
# Every important command used throughout Weeks 1-5
# Organized by category for quick reference
# ============================================================


# ============================================================
# WSL — LINUX BASICS
# ============================================================

# Verify you are inside Linux (not Windows)
uname -a

# Check current directory
pwd

# List files and folders
ls
ls -la                    # detailed view with hidden files

# Navigate directories
cd ~/techend-ai-backend   # go to project
cd ..                     # go up one level
cd ~                      # go to home directory

# Create directories
mkdir foldername
mkdir -p app/core         # create nested folders at once

# Create empty files
touch filename.py
touch app/__init__.py

# Copy files
cp source.txt destination.txt
cp source.txt ~/project/  # copy to folder

# Move or rename files
mv oldname.py newname.py
mv file.txt ~/project/

# Delete files and folders
rm filename.txt
rm -rf foldername/        # delete folder and everything inside (careful)

# Read file contents
cat filename.txt
cat app/config.py

# Find files
find . -name "*.py" | sort          # find all Python files
find . -type f | sort               # find all files
find . -not -path './.git/*' | sort # exclude git folder

# Check file type
file filename.pdf

# View file in hex
xxd filename | head -5

# Write text to file
echo "Hello World" > newfile.txt    # overwrite
echo "More text" >> existing.txt    # append

# Generate a secure random key
python3 -c "import secrets; print(secrets.token_hex(32))"

# Filter output
cat file.txt | grep "keyword"       # find lines containing keyword
command 2>&1 | grep -E "(error|warning)"  # filter errors


# ============================================================
# PYTHON
# ============================================================

# Check Python version
python3 --version

# Run Python one-liner
python3 -c "print('hello world')"
python3 -c "import secrets; print(secrets.token_hex(32))"

# Install packages (in WSL directly)
pip install package-name --break-system-packages

# Install ruff linter
pip install ruff

# Format JSON output
echo '{"key":"value"}' | python3 -m json.tool

# Quick math
python3 -c "import numpy as np; print(np.dot([1,2],[3,4]))"

# Check cosine similarity (used in Week 3)
python3 -c "
from app.core.embeddings import get_embedding_model
import numpy as np

embedder = get_embedding_model()
sentences = [
    'payment terms are due in 30 days',
    'invoice must be settled within a month',
    'the weather is sunny today'
]
vectors = embedder.embed_documents(sentences)
v1, v2, v3 = [np.array(v) for v in vectors]

def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

print(f'Payment vs Invoice:  {cosine_similarity(v1, v2):.4f}')
print(f'Payment vs Weather:  {cosine_similarity(v1, v3):.4f}')
print(f'Invoice vs Weather:  {cosine_similarity(v2, v3):.4f}')
"


# ============================================================
# DOCKER — CORE COMMANDS
# ============================================================

# Check Docker version
docker --version
docker compose version

# Build and start containers
docker compose up                   # start (no rebuild)
docker compose up --build           # rebuild image then start
docker compose up -d                # start in background (detached)
docker compose up --build -d        # rebuild and start in background

# Stop containers
docker compose down                 # stop and remove containers
docker compose stop                 # stop without removing

# View running containers
docker ps
docker ps -a                        # include stopped containers

# View logs
docker compose logs api             # all logs
docker compose logs api -f          # follow logs live (Ctrl+C to stop)
docker compose logs api --tail=50   # last 50 lines

# Open shell inside running container
docker compose exec api bash
docker compose exec api sh

# Run command inside container
docker compose exec api python3 --version
docker compose exec api pip list
docker compose exec api python3 -c "from app.config import get_settings; print(get_settings())"

# Check container resource usage
docker stats

# List Docker images
docker images

# Remove unused images
docker image prune

# Remove everything (containers, images, volumes)
docker system prune -a


# ============================================================
# DOCKER — PROJECT SPECIFIC
# ============================================================

# Verify settings loaded correctly
docker compose exec api python3 -c "
from app.config import get_settings
s = get_settings()
print('Model:', s.LLM_MODEL)
print('Max tokens:', s.LLM_MAX_TOKENS)
print('API key present:', bool(s.GROQ_API_KEY))
print('Environment:', s.ENVIRONMENT)
"

# Test embedding model
docker compose exec api python3 -c "
from app.core.embeddings import get_embedding_model
print('Loading embedding model...')
embedder = get_embedding_model()
vectors = embedder.embed_documents(['payment terms', 'invoice dates'])
print(f'Vector dimensions: {len(vectors[0])}')
print('Embedding model working!')
"

# Check passlib version
docker compose exec api python3 -c "import passlib; print(passlib.__version__)"

# Import test (check for errors)
docker compose exec api python -c "import app.main"

# Check installed packages
docker compose exec api pip list | grep langchain
docker compose exec api pip list | grep chroma


# ============================================================
# TESTING
# ============================================================

# Run all tests
docker compose exec api pytest tests/ -v

# Run specific test file
docker compose exec api pytest tests/test_auth.py -v

# Run specific test class
docker compose exec api pytest tests/test_auth.py::TestLogin -v

# Run specific test function
docker compose exec api pytest tests/test_auth.py::TestLogin::test_login_success -v

# Run with output (show print statements)
docker compose exec api pytest tests/ -v -s

# Run and stop on first failure
docker compose exec api pytest tests/ -v -x

# Show test coverage (if coverage installed)
docker compose exec api pytest tests/ --cov=app


# ============================================================
# SQLITE DATABASE
# ============================================================

# Open SQLite interactive shell
docker compose exec api sqlite3 auth.db

# Inside SQLite shell commands:
# .tables                    — list all tables
# .schema users              — show users table structure
# .schema agent_logs         — show agent_logs table structure
# .quit                      — exit shell
# .mode column               — column display mode
# .headers on                — show column headers

# View all users
docker compose exec api sqlite3 auth.db "SELECT id, email, username, is_active, created_at FROM users;"

# View all agent logs
docker compose exec api sqlite3 auth.db "SELECT id, task, tools_used, steps_count, tokens_used, duration_seconds, created_at FROM agent_logs;"

# Count records
docker compose exec api sqlite3 auth.db "SELECT COUNT(*) FROM users;"
docker compose exec api sqlite3 auth.db "SELECT COUNT(*) FROM agent_logs;"

# Delete all users
docker compose exec api sqlite3 auth.db "DELETE FROM users;"

# Delete all agent logs
docker compose exec api sqlite3 auth.db "DELETE FROM agent_logs;"

# Delete specific user
docker compose exec api sqlite3 auth.db "DELETE FROM users WHERE email='test@test.com';"

# Full database reset
docker compose down
rm auth.db
docker compose up

# Delete ChromaDB vectors (all uploaded documents)
docker compose down
docker volume rm techend-ai-backend_chroma_data
docker compose up


# ============================================================
# CHROMADB — VECTOR STORE
# ============================================================

# Clean up duplicate documents by filename
docker compose exec api python3 -c "
from app.core.vectorstore import get_vectorstore
vs = get_vectorstore()
vs._collection.delete(where={'filename': 'test_doc.txt'})
print('Cleaned up duplicate documents')
"

# Count vectors in collection
docker compose exec api python3 -c "
from app.core.vectorstore import get_vectorstore
vs = get_vectorstore()
count = vs._collection.count()
print(f'Total vectors stored: {count}')
"

# List all documents
docker compose exec api python3 -c "
from app.core.vectorstore import get_vectorstore
vs = get_vectorstore()
results = vs._collection.get(include=['metadatas'])
seen = {}
for m in results['metadatas']:
    doc_id = m.get('doc_id')
    if doc_id and doc_id not in seen:
        seen[doc_id] = m.get('filename')
for doc_id, filename in seen.items():
    print(f'{doc_id}: {filename}')
"


# ============================================================
# GIT — SETUP
# ============================================================

# Configure git identity (do once)
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
git config --global init.defaultBranch main

# Add useful alias
git config --global alias.graph "log --oneline --graph --decorate --all"

# Initialize new repo
git init

# Connect to GitHub remote
git remote add origin https://github.com/username/repo.git
git remote -v                       # verify remote


# ============================================================
# GIT — DAILY WORKFLOW
# ============================================================

# Check status
git status
git status -s                       # short format

# Stage changes
git add .                           # stage all changes
git add app/config.py               # stage specific file
git add app/                        # stage entire folder

# Commit
git commit -m "feat(auth): add rate limiting"

# Push
git push origin main
git push origin --tags              # push all tags
git push origin feature/branch-name

# Pull latest
git pull origin main

# View history
git log --oneline -10               # last 10 commits
git log --oneline --graph --decorate --all   # full visual graph
git graph                           # alias we created above


# ============================================================
# GIT — BRANCHING
# ============================================================

# Create and switch to new branch
git checkout -b feature/week5-ai-agent

# Switch between branches
git checkout main
git checkout feature/branch-name

# List all branches
git branch                          # local only
git branch -a                       # local and remote

# Rename branch
git branch -m master main

# Delete branch
git branch -d feature/branch-name          # delete local (safe)
git branch -D feature/branch-name          # force delete local
git push origin --delete feature/branch-name  # delete remote

# Merge branch into main
git checkout main
git merge feature/branch-name --no-ff
# --no-ff creates a merge commit preserving branch history


# ============================================================
# GIT — TAGS
# ============================================================

# Create annotated tag
git tag -a v0.1-core-assets -m "Core functionality complete"
git tag -a v0.2-production-hardened -m "Rate limiting, tests, middleware"
git tag -a v0.3-assets-complete -m "Assets 1-3 fully spec-complete"
git tag -a v0.4-week5-agent -m "Asset #4 AI Agent complete"
git tag -a v0.4-week5-complete -m "Asset #4 fully spec-complete"

# List all tags
git tag
git tag -l "v0.*"                   # filter by pattern

# Push tags
git push origin --tags              # push all tags
git push origin v0.1-core-assets    # push specific tag

# Return to a specific tag (read-only)
git checkout v0.1-core-assets

# Delete tag
git tag -d v0.1-core-assets         # delete local
git push origin --delete v0.1-core-assets  # delete remote


# ============================================================
# GIT — USEFUL OPERATIONS
# ============================================================

# See what changed in a file
git diff app/config.py

# See what changed since last commit
git diff HEAD

# Undo changes to a file (before staging)
git checkout -- app/config.py

# Unstage a file
git restore --staged app/config.py

# Amend last commit message
git commit --amend -m "new message"

# View a specific commit
git show abc1234

# Search commit history
git log --oneline --all | grep "rate limit"


# ============================================================
# VS CODE — USEFUL SHORTCUTS
# ============================================================

# Open VS Code connected to WSL project
code .

# In VS Code terminal:
# Ctrl + `          — open terminal
# Ctrl + Shift + P  — command palette
# Ctrl + P          — quick file open
# Ctrl + ,          — settings
# Ctrl + Shift + E  — file explorer
# Ctrl + Shift + G  — git panel
# Ctrl + Shift + X  — extensions


# ============================================================
# NETWORK / ENVIRONMENT
# ============================================================

# Check what's running on port 8000
lsof -i :8000

# Kill process on port 8000
kill -9 $(lsof -t -i:8000)

# Check environment variables inside container
docker compose exec api env | grep -E "(LLM|GROQ|DATABASE|SECRET)"

# Verify .env is not committed
git status | grep .env              # should show nothing

# Check .gitignore
cat .gitignore


# ============================================================
# CURL — QUICK REFERENCE
# ============================================================

# Flags explained:
# -s          silent (no progress bar)
# -X POST     HTTP method
# -H          header
# -d          request body data
# -F          form data (file upload)
# -c file     save cookies to file
# -b file     send cookies from file
# -v          verbose (show full headers)
# --no-buffer print output immediately (streaming)
# 2>&1        redirect stderr to stdout
# | python3 -m json.tool   format JSON output
# | grep "keyword"         filter output

# Test if server is responding
curl -s http://localhost:8000/health

# Full verbose request (see all headers)
curl -v http://localhost:8000/health 2>&1

# Send JSON body
curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"om@techend.com","password":"SecurePass1"}'

# Upload a file
curl -s -X POST http://localhost:8000/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@test_doc.txt"

# Stream response
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"user_message":"Hello","stream":true}' \
  --no-buffer


# ============================================================
# PACKAGE MANAGEMENT
# ============================================================

# Add package to requirements.txt then rebuild
echo "newpackage==1.0.0" >> requirements.txt
docker compose down
docker compose up --build

# Check for dependency conflicts
docker compose up --build 2>&1 | grep "ERROR\|conflict"

# List installed packages inside container
docker compose exec api pip list
docker compose exec api pip list | grep fastapi
docker compose exec api pip show langchain    # detailed info


# ============================================================
# PROJECT STRUCTURE VERIFICATION
# ============================================================

# View complete file structure
find . -not -path './.git/*' -not -path './__pycache__/*' | sort

# View only Python files
find . -name "*.py" | sort

# Count lines of code
find . -name "*.py" | xargs wc -l | tail -1

# View folder structure (2 levels deep)
find . -maxdepth 2 -type d | sort


# ============================================================
# USEFUL ONE-LINERS
# ============================================================

# Login and immediately run another command
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"om@techend.com","password":"SecurePass1"}' \
  -c cookies.txt | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
echo "Token: $TOKEN"

# Then use $TOKEN in subsequent commands
curl -s http://localhost:8000/auth/me \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool

# Create test document and upload in one go
echo "Test content here" > /tmp/test.txt && \
curl -s -X POST http://localhost:8000/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/tmp/test.txt" | python3 -m json.tool

# Watch logs while running a command (two terminals)
# Terminal 1: docker compose logs api -f
# Terminal 2: run your curl command