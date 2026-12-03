# `/tests` Directory

Automated test suites for AutoFlow.

## Structure
- `backend/`: Pytest async test suite testing API routers, SQLAlchemy database operations, JWT authentication flow, and health endpoints.
  - `conftest.py`: Shared pytest fixtures using in-memory SQLite for speed and isolation.
  - `test_auth.py`: User registration, login, JWT verification, and unauthorized access tests.

## Running Tests

From the backend directory or monorepo root:
```bash
cd backend
python -m pytest ../tests
```
