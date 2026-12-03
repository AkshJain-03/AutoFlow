# AutoFlow API Documentation

Base URL: `/api`

All protected endpoints require HTTP Bearer Authorization header:
```
Authorization: Bearer <access_token>
```

---

## 1. System Health

### `GET /api/health`
Returns system and database connectivity status.

**Response (200 OK)**:
```json
{
  "status": "online",
  "system": "AutoFlow API",
  "database": "healthy"
}
```

---

## 2. Authentication

### `POST /api/auth/register`
Register a new user.

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (201 Created)**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2026-08-07T10:00:00Z"
}
```

---

### `POST /api/auth/login`
Authenticate user credentials and receive JWT token.

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (200 OK)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2026-08-07T10:00:00Z"
  }
}
```

---

### `GET /api/auth/me`
Get profile of currently logged-in user. *(Requires Bearer Token)*

**Response (200 OK)**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2026-08-07T10:00:00Z"
}
```

---

## 3. Workflows *(Requires Bearer Token)*

### `POST /api/workflows`
Create a new structured workflow with actions.

**Request Body**:
```json
{
  "title": "Backup React App",
  "description": "Backup my React project every Friday",
  "trigger_type": "weekly",
  "trigger_config": {
    "day_of_week": "friday",
    "time": "18:00"
  },
  "actions": [
    {
      "action_type": "compress_folders",
      "params": { "folder_path": "/src/react-app", "output_zip": "/backups/app.zip" },
      "order": 0
    },
    {
      "action_type": "generate_readme",
      "params": { "output_path": "/backups/README.md" },
      "order": 1
    }
  ]
}
```

**Response (201 Created)**:
```json
{
  "id": 1,
  "user_id": 1,
  "title": "Backup React App",
  "description": "Backup my React project every Friday",
  "trigger_type": "weekly",
  "trigger_config": { "day_of_week": "friday", "time": "18:00" },
  "is_active": true,
  "created_at": "2026-08-07T10:30:00Z",
  "updated_at": "2026-08-07T10:30:00Z",
  "actions": [
    {
      "id": 1,
      "order": 0,
      "action_type": "compress_folders",
      "params": { "folder_path": "/src/react-app", "output_zip": "/backups/app.zip" }
    },
    {
      "id": 2,
      "order": 1,
      "action_type": "generate_readme",
      "params": { "output_path": "/backups/README.md" }
    }
  ]
}
```

---

### `GET /api/workflows`
List user's workflows with pagination and optional filtering.

---

### `GET /api/workflows/{id}`
Retrieve details of a single workflow by ID.

---

### `PUT /api/workflows/{id}`
Full update of workflow properties and actions.

---

### `PATCH /api/workflows/{id}`
Partial update of workflow properties (e.g. toggle `is_active`).

---

### `DELETE /api/workflows/{id}`
Delete workflow and cascade delete its action steps. *(204 No Content)*

---

### `POST /api/workflows/{id}/execute`
Trigger manual execution of a workflow. Runs all action steps in order and creates an `Execution` log record.

**Response (200 OK)**:
```json
{
  "id": 1,
  "workflow_id": 1,
  "status": "success",
  "started_at": "2026-08-07T10:41:00Z",
  "finished_at": "2026-08-07T10:41:01Z",
  "log": "=== AutoFlow Execution Started for Workflow 'Backup React App' (ID: 1) ===\n[Step 1/2] Action: compress_folders...\nResult: ✓ Compressed /src/react-app to zip archive: /backups/app.zip\n[Step 2/2] Action: generate_readme...\nResult: ✓ Generated README.md file at '/backups/README.md'\n=== Execution COMPLETED SUCCESSFULLY in 0.85s ===",
  "error_message": null,
  "created_at": "2026-08-07T10:41:00Z"
}
```

---

## 4. Background Scheduler (APScheduler Integration)

AutoFlow integrates an asynchronous background job scheduler (`AsyncIOScheduler`) tied to the FastAPI application lifespan.

- **Lifespan Synchronization**: On server startup, all active non-manual workflows are automatically queried from the database and registered with APScheduler.
- **Dynamic Job Synchronization**:
  - `POST /api/workflows` — Automatically registers a background job if `trigger_type != manual`.
  - `PUT /api/workflows/{id}` & `PATCH /api/workflows/{id}` — Re-schedules the workflow or removes the job if deactivated (`is_active=false`).
  - `DELETE /api/workflows/{id}` — Removes the scheduled background job automatically.

**Supported Trigger Types**:
- `daily`: `CronTrigger(hour=HH, minute=MM)`
- `weekly`: `CronTrigger(day_of_week=dow, hour=HH, minute=MM)`
- `monthly`: `CronTrigger(day=dom, hour=HH, minute=MM)`
- `specific_date`: `DateTrigger(run_date=ISO_STRING)`
- `on_startup`: Fires once immediately when the server starts up.

---

## 5. Analytics & Dashboard Metrics *(Requires Bearer Token)*

### `GET /api/analytics/overview`
Returns comprehensive dashboard analytics for the authenticated user.

**Response (200 OK)**:
```json
{
  "workflows": {
    "total": 5,
    "active": 4,
    "inactive": 1,
    "trigger_breakdown": { "daily": 2, "manual": 2, "weekly": 1 }
  },
  "executions": {
    "total": 12,
    "by_status": { "success": 10, "failed": 2 },
    "success_rate": 83.3,
    "recent": [
      {
        "id": 12,
        "workflow_id": 3,
        "status": "success",
        "started_at": "2026-08-07T10:00:00",
        "finished_at": "2026-08-07T10:00:02",
        "duration_seconds": 2.01,
        "created_at": "2026-08-07T10:00:00"
      }
    ]
  },
  "prompts": {
    "total_parsed": 8,
    "valid_parsed": 6,
    "parse_success_rate": 75.0
  },
  "top_actions": { "create_folders": 5, "compress_folders": 3, "git_commit": 2 }
}
```

---

## 6. Prompts & AI Parsing *(Requires Bearer Token)*

### `POST /api/prompts/parse`
Translate natural language prompt into structured workflow JSON via local Ollama LLM and validate against JSON Schema.

---

### `GET /api/prompts/history`
List prompt parsing history for authenticated user.

---

### `GET /api/prompts/models`
Get available Ollama models and server configuration.

---

## 5. Executions *(Requires Bearer Token)*

### `GET /api/workflows/{workflow_id}/executions`
List execution history logs for a specific workflow.

---

### `GET /api/executions/{id}`
Get detailed log output of a specific execution run.
