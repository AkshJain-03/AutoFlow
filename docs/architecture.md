# AutoFlow System Architecture

AutoFlow is designed with a clean, decoupled monorepo architecture. 

## Architectural Diagram

```mermaid
graph TD
    Client[React SPA Frontend] -->|REST API + JWT| FastAPI[FastAPI Backend]
    
    subgraph Backend Core
        FastAPI --> Auth[Auth Service & JWT Middleware]
        FastAPI --> PromptInterpreter[LangChain Prompt Interpreter]
        FastAPI --> WorkflowEngine[Execution Engine]
        FastAPI --> Scheduler[APScheduler Service]
    end

    subgraph Data & AI Services
        PromptInterpreter -->|HTTP API| Ollama[Ollama Local LLM]
        FastAPI -->|Async Engine| DB[(PostgreSQL)]
        WorkflowEngine -->|Logs & Execution Status| DB
        Scheduler -->|Trigger Execution| WorkflowEngine
    end

    subgraph Execution Modules
        WorkflowEngine --> FileOps[File & Zip Operations]
        WorkflowEngine --> GitOps[Git Commit / Push]
        WorkflowEngine --> DocOps[PDF / QR / Report Generator]
    end
```

## Core Pipeline

1. **Prompt Entry**: User inputs a natural language command (e.g. *"Backup my React project every Friday and generate a README"*).
2. **LangChain & Ollama Parsing**: The prompt is processed through a structured output prompt template using Ollama (`llama3`).
3. **JSON Validation**: Output is strict JSON validated against `shared/workflow_schema.json`.
4. **Execution / Scheduling**:
   - If manual: Execution engine processes actions sequentially.
   - If scheduled: APScheduler stores job in DB and registers cron/interval trigger.
5. **Logging & History**: Execution status, log outputs, and parameters are stored in PostgreSQL.
