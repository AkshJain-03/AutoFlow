# AutoFlow 🚀

> **Prompt-Driven Intelligent Workflow Automation System Using Open-Source Technologies**

AutoFlow is a modern, modular, open-source workflow automation system. Unlike conventional drag-and-drop workflow builders, AutoFlow enables users to describe complex multi-step automated workflows using natural language prompts. It interprets requests using local LLMs (via Ollama & LangChain), constructs validated JSON workflow schemas, schedules background jobs via APScheduler, and executes 19+ real-world file, document, and git action handlers reliably.

---

## ✨ Key Features

- 🤖 **AI Prompt Parser**: Translate natural language prompt into structured, validated workflow JSON schemas using local Ollama LLMs (`llama3`, `mistral`, `qwen`, `gemma`).
- ⚡ **Workflow Execution Engine**: 19 robust action handlers for file manipulation (`create_folders`, `compress_folders`, `extract_zip`, `backup_folders`, `organize_downloads`), document processing (`merge_pdfs`, `convert_md_to_pdf`, `generate_readme`, `generate_qr_code`, `generate_reports`), and Git automation (`git_commit`, `git_push`).
- ⏰ **Background Scheduler**: Asynchronous `APScheduler` (`AsyncIOScheduler`) tied to FastAPI application lifespan for `daily`, `weekly`, `monthly`, `specific_date`, and `on_startup` background execution.
- 📊 **Dashboard Analytics & Terminal Log Viewer**: 3-tab dashboard featuring real-time success rate ring charts, trigger breakdown statistics, top actions leaderboard, execution history, and a dark-mode terminal log viewer.
- 🎨 **Workflow Template Gallery**: 8 pre-built automation templates with one-click instantiation.
- 🔐 **JWT Authentication & Ownership Isolation**: Secure passlib password hashing and JWT bearer token protection.
- 🐳 **Docker Production Ready**: Containerized multi-stage builds with Nginx frontend reverse proxy and PostgreSQL database.

---

## 🏗 System Architecture

```mermaid
flowchart TD
    User([User Prompt]) --> Frontend[React + Vite UI]
    Frontend --> API[FastAPI Backend Router]
    API --> Interpreter[Prompt Interpreter / LangChain]
    Interpreter --> LLM[Local Ollama LLM]
    LLM --> JSON[Validated Workflow JSON]
    JSON --> Engine[Workflow Execution Engine]
    Engine --> Actions[File / Git / PDF / System Actions]
    Engine --> Logger[Execution Logger]
    Logger --> DB[(PostgreSQL Database)]
    API --> Scheduler[APScheduler]
    Scheduler --> Engine
```

---

## 📁 Repository Structure

- `frontend/`: React SPA built with Vite, TailwindCSS, and Axios.
- `backend/`: FastAPI backend with SQLAlchemy, JWT Auth, Ollama/LangChain integration, APScheduler, and execution engine.
- `shared/`: Shared JSON schemas (`workflow_schema.json`), template definitions (`templates.json`), and constants (`constants.py`).
- `docker/`: Multi-stage Dockerfiles (`Dockerfile.backend`, `Dockerfile.frontend`) and Nginx reverse proxy configuration.
- `docs/`: Architecture diagrams (`architecture.md`), API specifications (`api.md`), and production deployment guide (`deployment.md`).
- `scripts/`: Shell setup scripts (`setup.sh`).
- `tests/`: Pytest suite (`test_auth.py`, `test_workflows.py`, `test_prompts.py`, `test_executor.py`, `test_scheduler.py`, `test_analytics.py`, `test_e2e.py`).
- `PROJECT_MANIFEST.md`: Single source of truth for session recovery and project milestones.

---

## 🚀 Quick Start (Development)

### Prerequisites
- Python 3.11+
- Node.js 20+ & npm
- Docker & Docker Compose
- Ollama (`ollama pull llama3`)

### 1. Environment Setup
```bash
./scripts/setup.sh
```

### 2. Run with Docker Compose
```bash
docker compose up -d --build
```
Access points:
- **Frontend UI**: http://localhost:3000
- **Backend API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

---

## 🧪 Testing

Run the full pytest suite (44 backend & e2e integration tests):

```bash
cd backend
source venv/bin/activate
pytest ../tests/backend -v
```

---

## 📖 Documentation & Links

- 📐 [Architecture Documentation](file:///Users/akshjain/AutoFlow/docs/architecture.md)
- 🔌 [API Specification](file:///Users/akshjain/AutoFlow/docs/api.md)
- 🐳 [Production Deployment Guide](file:///Users/akshjain/AutoFlow/docs/deployment.md)
- 📜 [Single Source of Truth Manifest](file:///Users/akshjain/AutoFlow/PROJECT_MANIFEST.md)

---

## 📜 License

MIT License. Built strictly using open-source libraries.
