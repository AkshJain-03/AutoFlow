# AutoFlow Production Deployment Guide

This guide covers deploying **AutoFlow** (Prompt-Driven Intelligent Workflow Automation System) to local development, staging, or production environments using Docker Compose or standalone bare-metal/VM setups.

---

## 1. System Requirements & Prerequisites

| Requirement | Minimum Version | Notes |
|---|---|---|
| **Python** | 3.11+ | Backend service runtime |
| **Node.js** | 20.0+ | Frontend build toolchain (Vite) |
| **Docker & Docker Compose** | v24+ / Compose v2+ | Container orchestration |
| **PostgreSQL** | 15.0+ | Relational database (SQLite for local dev/testing) |
| **Ollama** | Latest | Local LLM runtime (`llama3`, `mistral`, `qwen`, `gemma`) |

---

## 2. Architecture Overview

```
                        ┌────────────────────────────────────────┐
                        │              Nginx (Port 80)           │
                        │           Frontend Static Build        │
                        └───────────────────┬────────────────────┘
                                            │
                                 /api/* Proxy Pass
                                            │
                                            ▼
                        ┌────────────────────────────────────────┐
                        │          FastAPI Backend (Port 8000)   │
                        │  - JWT Authentication                  │
                        │  - Workflow CRUD & Execution Engine    │
                        │  - APScheduler (AsyncIOScheduler)      │
                        │  - Analytics Engine                    │
                        └───────┬────────────────┬───────────────┘
                                │                │
                       AsyncPG  │                │ HTTP API (:11434)
                                ▼                ▼
                        ┌──────────────┐  ┌──────────────┐
                        │  PostgreSQL  │  │    Ollama    │
                        │  Database    │  │  (Local LLM) │
                        └──────────────┘  └──────────────┘
```

---

## 3. Quick-Start with Docker Compose (Recommended)

### Step 1: Clone Repository & Create `.env`
```bash
git clone https://github.com/your-org/autoflow.git
cd autoflow
cp .env.example .env
```

### Step 2: Configure Environment Variables
Edit `.env` for production defaults:
```env
ENVIRONMENT=production
JWT_SECRET=your_secure_random_32_byte_secret_key_here
POSTGRES_USER=autoflow
POSTGRES_PASSWORD=your_secure_db_password
POSTGRES_DB=autoflow_db
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3
ALLOWED_ORIGINS=https://autoflow.yourdomain.com
```

### Step 3: Start Services
```bash
docker compose up -d --build
```

### Step 4: Verify Deployment
- **Frontend UI**: `http://localhost:3000` (or configured domain)
- **API Health Check**: `curl http://localhost:8000/api/health`
- **Swagger API Docs**: `http://localhost:8000/docs`

---

## 4. Local Development Setup (Without Docker)

### 1. Backend Setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -e .

# Run development server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 3. Run Test Suite
```bash
cd backend
source venv/bin/activate
pytest ../tests/backend -v
```

---

## 5. Ollama AI Setup & Model Provisioning

AutoFlow requires a running Ollama daemon for prompt-to-workflow AI parsing:

1. **Install Ollama**:
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```
2. **Pull Supported Model**:
   ```bash
   ollama pull llama3
   ```
3. **Verify API Endpoint**:
   ```bash
   curl http://localhost:11434/api/tags
   ```

---

## 6. Environment Variables Reference

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` | `development` | Environment mode (`development` / `production`) |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async SQLAlchemy PostgreSQL connection URI |
| `SYNC_DATABASE_URL` | `postgresql://...` | Sync SQLAlchemy PostgreSQL URI (for Alembic) |
| `JWT_SECRET` | `super_secret_...` | JWT secret key (must be changed in production) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token expiration time in minutes (24h) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama HTTP daemon endpoint |
| `OLLAMA_MODEL` | `llama3` | Default Ollama LLM model |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | Comma-separated CORS allowed origins |

---

## 7. Production Security Checklist

- [ ] **Change `JWT_SECRET`**: Ensure a cryptographically strong 32+ byte string is set.
- [ ] **PostgreSQL Password**: Use a strong password in `POSTGRES_PASSWORD`.
- [ ] **HTTPS / TLS**: Place Nginx behind a reverse proxy terminating SSL/TLS (e.g., Let's Encrypt / Certbot / Cloudflare).
- [ ] **CORS Restrictions**: Set `ALLOWED_ORIGINS` strictly to your production domain.
- [ ] **Database Backups**: Schedule regular volume backups of `pgdata`.
