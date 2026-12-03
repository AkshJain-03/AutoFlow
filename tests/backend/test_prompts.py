import pytest
from unittest.mock import patch
from httpx import AsyncClient
from app.services.validator_service import validate_workflow_json


async def get_auth_token(client: AsyncClient, email: str = "promptuser@autoflow.org") -> str:
    payload = {"email": email, "password": "SecurePassword123!"}
    await client.post("/api/auth/register", json=payload)
    response = await client.post("/api/auth/login", json=payload)
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_get_prompt_models_list(client: AsyncClient):
    token = await get_auth_token(client, "models_user@autoflow.org")
    res = await client.get("/api/prompts/models", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert "default_model" in data
    assert "supported_models" in data
    assert "llama3" in data["supported_models"]


def test_validator_valid_workflow():
    valid_dict = {
        "title": "Backup Project",
        "description": "Daily backup of project files",
        "trigger": {
            "type": "daily",
            "time": "18:00"
        },
        "actions": [
            {
                "type": "compress_folders",
                "params": {"folder_path": "/src", "output_zip": "/backup.zip"}
            }
        ]
    }
    errors = validate_workflow_json(valid_dict)
    assert errors == []


def test_validator_invalid_workflow_missing_keys():
    invalid_dict = {
        "title": "Incomplete Workflow"
        # Missing trigger and actions
    }
    errors = validate_workflow_json(invalid_dict)
    assert len(errors) > 0


def test_validator_invalid_action_type():
    invalid_action_dict = {
        "title": "Bad Action Workflow",
        "trigger": {"type": "manual"},
        "actions": [
            {
                "type": "unsupported_action_name",
                "params": {}
            }
        ]
    }
    errors = validate_workflow_json(invalid_action_dict)
    assert len(errors) > 0


@pytest.mark.asyncio
async def test_parse_prompt_endpoint_with_mock(client: AsyncClient):
    token = await get_auth_token(client, "parse_user@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    mock_llm_dict = {
        "title": "Backup React App",
        "description": "Compress /src and generate a README",
        "trigger": {
            "type": "weekly",
            "day_of_week": "friday",
            "time": "18:00"
        },
        "actions": [
            {
                "type": "compress_folders",
                "params": {"folder_path": "/src/react-app", "output_zip": "/backups/app.zip"}
            },
            {
                "type": "generate_readme",
                "params": {"output_path": "/backups/README.md"}
            }
        ]
    }

    with patch("app.api.prompts.parse_prompt_to_workflow", return_value=mock_llm_dict):
        res = await client.post("/api/prompts/parse", json={
            "prompt": "Backup my React project every Friday and generate a README."
        }, headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert data["is_valid"] is True
        assert data["validation_errors"] == []
        assert data["parsed_workflow"]["title"] == "Backup React App"
        assert len(data["parsed_workflow"]["actions"]) == 2


@pytest.mark.asyncio
async def test_prompt_history_created(client: AsyncClient):
    token = await get_auth_token(client, "history_user@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    mock_llm_dict = {
        "title": "Organize Downloads",
        "trigger": {"type": "daily", "time": "00:00"},
        "actions": [
            {"type": "organize_downloads", "params": {}}
        ]
    }

    with patch("app.api.prompts.parse_prompt_to_workflow", return_value=mock_llm_dict):
        await client.post("/api/prompts/parse", json={
            "prompt": "Organize my downloads folder every midnight"
        }, headers=headers)

    res = await client.get("/api/prompts/history", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["prompt_text"] == "Organize my downloads folder every midnight"
    assert data["items"][0]["is_valid"] is True
