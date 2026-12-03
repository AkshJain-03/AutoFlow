# `/backend` — AutoFlow FastAPI Application

FastAPI backend application implementing async PostgreSQL connection, JWT authentication, Pydantic data validation, Ollama / LangChain workflow generation, and workflow execution services.

## Setup & Running

### Install Dependencies
```bash
python -m venv venv
source venv/bin/activate
pip install -e .[dev]
```

### Run Migrations
```bash
alembic upgrade head
```

### Run Server Locally
```bash
uvicorn app.main:app --reload --port 8000
```
Interactive API docs will be available at: http://localhost:8000/docs
