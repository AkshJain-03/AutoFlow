# PROJECT MANIFEST: AutoFlow

**Single Source of Truth for Session Recovery & Continuation**

---

## 1. Project Overview
- **Title**: AutoFlow — Prompt-Driven Intelligent Workflow Automation System Using Open-Source Technologies
- **Description**: Modular, prompt-driven automation system replacing drag-and-drop builders with natural language processing via local LLMs (Ollama) and FastAPI.
- **Tech Stack**:
  - **Frontend**: React, Vite, TailwindCSS
  - **Backend**: FastAPI, SQLAlchemy, Alembic, Pydantic, APScheduler, LangChain, Loguru
  - **Database**: PostgreSQL
  - **Auth**: JWT (passlib + python-jose)
  - **AI Engine**: Ollama (Llama3 / Mistral / Qwen / Gemma) + LangChain (`langchain-ollama`)
  - **Containerization**: Docker, Docker Compose

---

## 2. Monorepo Architecture Overview
```
/AutoFlow
├── /frontend         # React + Vite + Tailwind UI
├── /backend          # FastAPI REST API + Engine + Services
├── /shared           # Shared JSON Schemas, Enums & Constants
├── /docker           # Dockerfiles & Nginx Configs
├── /docs             # Architecture & API Documentation
├── /scripts          # Setup, seed, and maintenance scripts
├── /tests            # Integration & Unit test suite
├── PROJECT_MANIFEST.md # Single Source of Truth
├── docker-compose.yml
├── package.json
└── README.md
```

---

## 3. Current Status & Progress

- **Current Milestone**: ALL MILESTONES COMPLETED (100% DONE 🎉)
- **Completed Milestones**:
  - Milestone 1 (Project Architecture & Base Scaffolding)
  - Milestone 2 (Workflow Models & Database Schema & CRUD API)
  - Milestone 3 (Prompt Parser & Ollama/LangChain Integration)
  - Milestone 4 (Workflow Execution Engine)
  - Milestone 5 (APScheduler Integration & History/Logging)
  - Milestone 6 (Dashboard Analytics & Workflow Templates)
  - Milestone 7 (Testing, Optimization & Deployment Documentation)

### Detailed Milestone Checklist
- [x] **Milestone 1**: Foundation & Scaffolding
  - [x] Monorepo Root Files (`package.json`, `.env.example`, `.env`, `.gitignore`, `docker-compose.yml`, `README.md`, `pytest.ini`)
  - [x] `/shared` directory (`workflow_schema.json`, `constants.py`, `README.md`)
  - [x] `/backend` core (FastAPI app factory, database connection, user models, auth schemas, JWT auth service, login/register API endpoints, health endpoint, Alembic setup)
  - [x] `/frontend` core (Vite + React setup, TailwindCSS config, Auth Context, Axios API client, Login/Register pages, Dashboard page, Protected routes)
  - [x] `/docker` setup (`Dockerfile.backend`, `Dockerfile.frontend`, `nginx.conf`)
  - [x] `/docs` setup (`architecture.md`, `api.md`, `README.md`)
  - [x] `/scripts` setup (`setup.sh`, `README.md`)
  - [x] `/tests` setup (`pytest` auth tests, `conftest.py`, `README.md`)
- [x] **Milestone 2**: Workflow Models & CRUD API
  - [x] `backend/app/models/workflow.py` — `Workflow` & `WorkflowAction` SQLAlchemy models
  - [x] `backend/app/models/execution.py` — `Execution` SQLAlchemy model
  - [x] `backend/app/models/__init__.py` — Exports User, Workflow, WorkflowAction, Execution
  - [x] `backend/app/schemas/workflow.py` — Pydantic schemas for Workflows and Actions
  - [x] `backend/app/schemas/execution.py` — Pydantic schemas for Executions
  - [x] `backend/app/api/workflows.py` — Full CRUD router (POST, GET list, GET by id, PUT, PATCH, DELETE)
  - [x] `backend/app/api/executions.py` — Read-only execution history router
  - [x] `backend/app/api/__init__.py` — Registered `workflows_router` and `executions_router`
  - [x] `tests/backend/test_workflows.py` — 9 unit/integration test cases
  - [x] `docs/api.md` — Updated API documentation for Workflow & Execution endpoints
- [x] **Milestone 3**: Prompt Parser & Ollama/LangChain Integration
  - [x] `backend/pyproject.toml` — Added `langchain-ollama>=0.1.0` and `jsonschema>=4.21.0` dependencies
  - [x] `backend/app/services/validator_service.py` — JSON Schema validation using `jsonschema.validate()` against `shared/workflow_schema.json`
  - [x] `backend/app/services/prompt_service.py` — LangChain `PromptTemplate` + `langchain_ollama.OllamaLLM` prompt parser
  - [x] `backend/app/services/__init__.py` — Service exports
  - [x] `backend/app/schemas/prompt.py` — Pydantic schemas (`PromptRequest`, `PromptResponse`, `PromptHistoryResponse`)
  - [x] `backend/app/models/prompt_history.py` — `PromptHistory` SQLAlchemy model
  - [x] `backend/app/api/prompts.py` — API endpoints `POST /api/prompts/parse`, `GET /api/prompts/history`, `GET /api/prompts/models`
  - [x] `backend/app/api/__init__.py` — Registered `prompts_router`
  - [x] `frontend/src/pages/DashboardPage.jsx` — Connected prompt bar → parse API → workflow preview card → save workflow
  - [x] `tests/backend/test_prompts.py` — 6 test cases for JSON schema validation, models list, mock prompt parsing, and history logging
  - [x] `docs/api.md` — Documented Prompt API endpoints
- [x] **Milestone 4**: Workflow Execution Engine
  - [x] `backend/app/engine/__init__.py` — Package init
  - [x] `backend/app/engine/exceptions.py` — `ActionExecutionError` custom exception class
  - [x] `backend/app/engine/action_handlers/file_actions.py` — 11 file/folder action handlers (`rename_files`, `move_files`, `copy_files`, `delete_files`, `create_folders`, `compress_folders`, `extract_zip`, `backup_folders`, `organize_downloads`, `rename_assignments`, `generate_folder_structures`, `create_project_structure`)
  - [x] `backend/app/engine/action_handlers/doc_actions.py` — 5 document handlers (`merge_pdfs`, `convert_md_to_pdf`, `generate_readme`, `generate_qr_code`, `generate_reports`)
  - [x] `backend/app/engine/action_handlers/git_actions.py` — 2 git handlers (`git_commit`, `git_push`)
  - [x] `backend/app/engine/dispatcher.py` — `ACTION_REGISTRY` mapping 19 action types → handler functions + `dispatch_action()`
  - [x] `backend/app/engine/executor.py` — `WorkflowExecutor` runner creating `Execution` records and per-step console logging
  - [x] `backend/app/api/workflows.py` — Added `POST /api/workflows/{id}/execute` endpoint
  - [x] `frontend/src/pages/DashboardPage.jsx` — Added "Run" button per workflow card with loading spinner + status toast
  - [x] `tests/backend/test_executor.py` — 10 test cases using `tmp_path` for real file operations
  - [x] `docs/api.md` — Documented execution endpoint
- [x] **Milestone 5**: APScheduler Integration & History/Logging
  - [x] `backend/app/scheduler/__init__.py` — Package init exporting `workflow_scheduler` singleton
  - [x] `backend/app/scheduler/manager.py` — `WorkflowScheduler` class wrapping APScheduler `AsyncIOScheduler` with daily, weekly, monthly, specific_date, on_startup support
  - [x] `backend/app/main.py` — Merged `workflow_scheduler` startup & database sync into FastAPI lifespan event
  - [x] `backend/app/api/workflows.py` — Synced `workflow_scheduler.schedule_workflow` / `remove_workflow_job` on workflow create, update, patch, and delete endpoints
  - [x] `frontend/src/pages/DashboardPage.jsx` — Added "History" button per workflow card and terminal-styled execution log viewer modal
  - [x] `tests/backend/test_scheduler.py` — 7 test cases for trigger parsing, job registration, job removal, and replace existing job
  - [x] `docs/api.md` — Documented background scheduler behavior
  - [x] `PROJECT_MANIFEST.md` — Marked Milestone 5 complete
- [x] **Milestone 6**: Dashboard Analytics & Workflow Templates
  - [x] `backend/app/api/analytics.py` — Analytics API router with `GET /api/analytics/overview` endpoint (workflow stats, execution metrics, success rate, trigger breakdown, prompt history, top actions, recent executions)
  - [x] `backend/app/api/__init__.py` — Registered `analytics_router` under `/api/analytics`
  - [x] `shared/templates.json` — 8 pre-built workflow templates (Developer Daily Backup, Document Processor, Downloads Organizer, Git Auto-Committer, Project Scaffolder, QR Code Generator, Monthly Archive, Assignment Renamer)
  - [x] `frontend/src/pages/DashboardPage.jsx` — Added 3-tab navigation (Workflows / Analytics / Templates), SVG success rate ring chart, trigger breakdown progress bars, top actions leaderboard, recent executions timeline, template gallery with one-click "Use This Template" button
  - [x] `tests/backend/test_analytics.py` — 5 test cases (auth check, empty metrics, workflow metrics, execution tracking, trigger breakdown)
  - [x] `docs/api.md` — Documented analytics endpoint with response schema
  - [x] `PROJECT_MANIFEST.md` — Marked Milestone 6 complete
- [x] **Milestone 7**: Testing, Optimization & Deployment Documentation
  - [x] `tests/backend/test_e2e.py` — 3 end-to-end integration test cases covering user registration, login, workflow creation, execution, analytics verification, data isolation between multiple users, and scheduler job lifecycle (44 total backend tests passing)
  - [x] `backend/app/config.py` — Added production environment configuration validation (`JWT_SECRET` strength check)
  - [x] `docker/Dockerfile.backend` & `Dockerfile.frontend` — Verified multi-stage Docker builds
  - [x] `docker-compose.yml` — Container orchestration with PostgreSQL database, health checks, volume persistence, and environment variable passing
  - [x] `scripts/setup.sh` — Setup script with automated virtualenv setup, npm dependencies, and Ollama daemon diagnostics
  - [x] `docs/deployment.md` — Deployment guide covering Docker Compose, bare-metal local dev, PostgreSQL configuration, Ollama installation, and production security checklist
  - [x] `README.md` — Updated root documentation with feature badges, architecture diagram, repository layout, quick start guide, test execution instructions, and documentation links
  - [x] `PROJECT_MANIFEST.md` — Marked Milestone 7 complete and project fully completed

---

## 4. Complete Directory Layout
```
.
├── .env
├── .env.example
├── .gitignore
├── PROJECT_MANIFEST.md
├── README.md
├── docker-compose.yml
├── package.json
├── pytest.ini
├── backend
│   ├── README.md
│   ├── alembic.ini
│   ├── alembic
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions
│   │       └── .gitkeep
│   ├── app
│   │   ├── __init__.py
│   │   ├── api
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── executions.py
│   │   │   ├── health.py
│   │   │   ├── prompts.py
│   │   │   └── workflows.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── engine
│   │   │   ├── __init__.py
│   │   │   ├── action_handlers
│   │   │   │   ├── __init__.py
│   │   │   │   ├── doc_actions.py
│   │   │   │   ├── file_actions.py
│   │   │   │   └── git_actions.py
│   │   │   ├── dispatcher.py
│   │   │   ├── exceptions.py
│   │   │   └── executor.py
│   │   ├── main.py
│   │   ├── middleware
│   │   │   ├── __init__.py
│   │   │   └── auth_middleware.py
│   │   ├── models
│   │   │   ├── __init__.py
│   │   │   ├── execution.py
│   │   │   ├── prompt_history.py
│   │   │   ├── user.py
│   │   │   └── workflow.py
│   │   ├── scheduler
│   │   │   ├── __init__.py
│   │   │   └── manager.py
│   │   ├── schemas
│   │   │   ├── __init__.py
│   │   │   ├── execution.py
│   │   │   ├── prompt.py
│   │   │   ├── user.py
│   │   │   └── workflow.py
│   │   └── services
│   │       ├── __init__.py
│   │       ├── auth_service.py
│   │       ├── prompt_service.py
│   │       └── validator_service.py
│   └── pyproject.toml
├── docker
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── nginx.conf
├── docs
│   ├── README.md
│   ├── api.md
│   └── architecture.md
├── frontend
│   ├── README.md
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── src
│   │   ├── App.jsx
│   │   ├── api
│   │   │   └── client.js
│   │   ├── components
│   │   │   └── ProtectedRoute.jsx
│   │   ├── context
│   │   │   └── AuthContext.jsx
│   │   ├── index.css
│   │   ├── main.jsx
│   │   └── pages
│   │       ├── DashboardPage.jsx
│   │       ├── LoginPage.jsx
│   │       └── RegisterPage.jsx
│   ├── tailwind.config.js
│   └── vite.config.js
├── scripts
│   ├── README.md
│   └── setup.sh
├── shared
│   ├── README.md
│   ├── constants.py
│   └── workflow_schema.json
└── tests
    ├── README.md
    └── backend
        ├── conftest.py
        ├── test_auth.py
        ├── test_executor.py
        ├── test_prompts.py
        └── test_workflows.py
```

---

## 5. Active Database Schema

### `users` Table
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | Integer | PRIMARY KEY | User unique ID |
| `email` | String(255) | UNIQUE, NOT NULL, INDEX | User email |
| `hashed_password` | String(255) | NOT NULL | Password hash (bcrypt) |
| `is_active` | Boolean | DEFAULT true | User active status |
| `created_at` | DateTime(tz) | DEFAULT utcnow | Account creation timestamp |

### `workflows` Table
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | Integer | PRIMARY KEY | Workflow ID |
| `user_id` | Integer | FOREIGN KEY → `users.id`, NOT NULL, INDEX | Owner |
| `title` | String(255) | NOT NULL | Short title |
| `description` | Text | NULLABLE | Workflow description |
| `trigger_type` | String(50) | NOT NULL | Enum: manual, daily, weekly, monthly, specific_date, on_startup |
| `trigger_config` | JSON | NULLABLE | Schedule params |
| `is_active` | Boolean | DEFAULT true | Active status |
| `created_at` | DateTime(tz) | DEFAULT utcnow | Creation timestamp |
| `updated_at` | DateTime(tz) | DEFAULT utcnow | Last modification |

### `workflow_actions` Table
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | Integer | PRIMARY KEY | Action step ID |
| `workflow_id` | Integer | FOREIGN KEY → `workflows.id`, NOT NULL, INDEX | Parent workflow |
| `order` | Integer | DEFAULT 0, NOT NULL | Execution step order |
| `action_type` | String(50) | NOT NULL | Enum of 19 supported actions |
| `params` | JSON | DEFAULT {}, NOT NULL | Action parameters |

### `executions` Table
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | Integer | PRIMARY KEY | Execution log ID |
| `workflow_id` | Integer | FOREIGN KEY → `workflows.id`, NOT NULL, INDEX | Parent workflow |
| `status` | String(20) | DEFAULT 'pending', NOT NULL | Enum: pending, running, success, failed, cancelled |
| `started_at` | DateTime(tz) | NULLABLE | Start time |
| `finished_at` | DateTime(tz) | NULLABLE | End time |
| `log` | Text | NULLABLE | Console/execution output log |
| `error_message` | Text | NULLABLE | Failure exception trace |
| `created_at` | DateTime(tz) | DEFAULT utcnow | Log creation time |

### `prompt_history` Table
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | Integer | PRIMARY KEY | Prompt history ID |
| `user_id` | Integer | FOREIGN KEY → `users.id`, NOT NULL, INDEX | User |
| `prompt_text` | Text | NOT NULL | Natural language prompt text |
| `model_used` | String(100) | NOT NULL | Ollama model name |
| `parsed_json` | JSON | NULLABLE | Parsed workflow JSON |
| `is_valid` | Boolean | DEFAULT false | JSON schema validity |
| `error_message` | Text | NULLABLE | Validation error details |
| `created_at` | DateTime(tz) | DEFAULT utcnow | Creation timestamp |

---

## 6. Configured API Endpoints

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| GET | `/api/health` | Service health status | No |
| POST | `/api/auth/register` | Register new user account | No |
| POST | `/api/auth/login` | Authenticate user & get JWT | No |
| GET | `/api/auth/me` | Fetch authenticated user profile | Yes |
| POST | `/api/workflows` | Create a new workflow with actions | Yes |
| GET | `/api/workflows` | List workflows (paginated + search + filter) | Yes |
| GET | `/api/workflows/{id}` | Get single workflow details | Yes |
| PUT | `/api/workflows/{id}` | Replace workflow and actions | Yes |
| PATCH | `/api/workflows/{id}` | Partial update workflow properties | Yes |
| DELETE | `/api/workflows/{id}` | Delete workflow and cascade actions | Yes |
| POST | `/api/workflows/{id}/execute` | Trigger manual execution of a workflow | Yes |
| POST | `/api/prompts/parse` | Parse natural language prompt into workflow JSON | Yes |
| GET | `/api/prompts/history` | List prompt parsing history for user | Yes |
| GET | `/api/prompts/models` | List supported Ollama models | Yes |
| GET | `/api/workflows/{id}/executions` | List execution history for workflow | Yes |
| GET | `/api/executions/{id}` | Get single execution log details | Yes |
| GET | `/api/analytics/overview` | Dashboard analytics (workflow/execution/prompt metrics) | Yes |

---

## 7. Recovery Instructions for Next Agent

If an AI session ends, the new AI session MUST:
1. Read `PROJECT_MANIFEST.md` completely.
2. Verify existing directory files.
3. Check current milestone status.
4. Continue with the next pending task listed below.

### Next Pending Tasks — Milestone 7 (Testing, Optimization & Deployment Documentation)

**Implementation order (must follow exactly):**

| Step | File | Action |
|---|---|---|
| 1 | `tests/backend/test_e2e.py` | NEW — End-to-end integration tests covering full user journey (register → login → create workflow → execute → check analytics). |
| 2 | `backend/app/config.py` | MODIFY — Add production-ready config validation (required env vars check, DB URL validation). |
| 3 | `docker/Dockerfile.backend` | VERIFY/MODIFY — Ensure production Docker build works with pip install, correct COPY paths, and uvicorn CMD. |
| 4 | `docker/Dockerfile.frontend` | VERIFY/MODIFY — Ensure production Docker build works with npm build and nginx static serving. |
| 5 | `docker-compose.yml` | MODIFY — Add PostgreSQL service, volume mounts, health checks, and networking for production deployment. |
| 6 | `scripts/setup.sh` | MODIFY — Update setup script with complete local development instructions (venv creation, dependency install, env file generation, DB migration). |
| 7 | `docs/deployment.md` | NEW — Comprehensive deployment guide (Docker Compose, environment variables, PostgreSQL setup, Ollama setup, production checklist). |
| 8 | `README.md` | MODIFY — Update root README with final feature list, screenshots section, architecture overview, and quick start guide. |
| 9 | `PROJECT_MANIFEST.md` | MODIFY — Mark Milestone 7 complete and project as DONE. |

**Key considerations:**
- All 41 existing backend tests must continue passing after changes
- Docker builds should work without access to local filesystem paths
- PostgreSQL should be the production database (SQLite for dev/test only)
- Ollama must be documented as a required external dependency

**Verification command:**
```bash
backend/venv/bin/python -m pytest tests/backend
```


