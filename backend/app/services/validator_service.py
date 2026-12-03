import json
from pathlib import Path
from typing import Dict, Any, List
import jsonschema

_SCHEMA_CACHE: Dict[str, Any] = None


def get_workflow_schema_path() -> Path:
    """Resolve absolute path to shared/workflow_schema.json relative to project root."""
    # File is in backend/app/services/validator_service.py -> project root is 3 levels up
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    schema_path = project_root / "shared" / "workflow_schema.json"
    return schema_path


def load_workflow_schema() -> Dict[str, Any]:
    """Load and cache workflow_schema.json from disk."""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is None:
        schema_path = get_workflow_schema_path()
        if not schema_path.exists():
            raise FileNotFoundError(f"Workflow schema file not found at: {schema_path}")
        with open(schema_path, "r", encoding="utf-8") as f:
            _SCHEMA_CACHE = json.load(f)
    return _SCHEMA_CACHE


def validate_workflow_json(data: Dict[str, Any]) -> List[str]:
    """
    Validate workflow dict against shared/workflow_schema.json.
    Returns an empty list if valid, or a list of human-readable error messages if invalid.
    """
    schema = load_workflow_schema()
    validator = jsonschema.Draft7Validator(schema)
    errors = list(validator.iter_errors(data))

    if not errors:
        return []

    error_messages = []
    for err in errors:
        path = ".".join(str(p) for p in err.path) if err.path else "root"
        error_messages.append(f"[{path}]: {err.message}")

    return error_messages
