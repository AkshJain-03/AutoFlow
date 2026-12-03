import pytest
from httpx import AsyncClient


async def get_auth_token(client: AsyncClient, email: str = "workflowuser@autoflow.org") -> str:
    payload = {"email": email, "password": "SecurePassword123!"}
    await client.post("/api/auth/register", json=payload)
    response = await client.post("/api/auth/login", json=payload)
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_create_workflow(client: AsyncClient):
    token = await get_auth_token(client, "create_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "title": "Backup React App",
        "description": "Backup my React project every Friday",
        "trigger_type": "weekly",
        "trigger_config": {"day_of_week": "friday", "time": "18:00"},
        "actions": [
            {
                "action_type": "compress_folders",
                "params": {"folder_path": "/src/react-app", "output_zip": "/backups/app.zip"},
                "order": 0
            },
            {
                "action_type": "generate_readme",
                "params": {"output_path": "/backups/README.md"},
                "order": 1
            }
        ]
    }

    res = await client.post("/api/workflows", json=payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Backup React App"
    assert data["trigger_type"] == "weekly"
    assert len(data["actions"]) == 2
    assert data["actions"][0]["action_type"] == "compress_folders"
    assert data["actions"][1]["action_type"] == "generate_readme"


@pytest.mark.asyncio
async def test_list_workflows(client: AsyncClient):
    token = await get_auth_token(client, "list_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(3):
        payload = {
            "title": f"Workflow {i}",
            "trigger_type": "manual",
            "actions": [{"action_type": "create_folders", "params": {"path": f"/tmp/folder{i}"}}]
        }
        await client.post("/api/workflows", json=payload, headers=headers)

    res = await client.get("/api/workflows?page=1&page_size=10", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["page"] == 1


@pytest.mark.asyncio
async def test_get_workflow_by_id(client: AsyncClient):
    token = await get_auth_token(client, "get_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = await client.post("/api/workflows", json={
        "title": "Specific Workflow",
        "trigger_type": "daily",
        "actions": [{"action_type": "organize_downloads", "params": {}}]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    res = await client.get(f"/api/workflows/{wf_id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["id"] == wf_id
    assert res.json()["title"] == "Specific Workflow"


@pytest.mark.asyncio
async def test_update_workflow(client: AsyncClient):
    token = await get_auth_token(client, "update_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = await client.post("/api/workflows", json={
        "title": "Original Title",
        "trigger_type": "manual",
        "actions": [{"action_type": "copy_files", "params": {"src": "/a", "dest": "/b"}}]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    update_payload = {
        "title": "Updated Title",
        "description": "Added description",
        "trigger_type": "daily",
        "trigger_config": {"time": "09:00"},
        "actions": [{"action_type": "move_files", "params": {"src": "/a", "dest": "/c"}}]
    }
    put_res = await client.put(f"/api/workflows/{wf_id}", json=update_payload, headers=headers)
    assert put_res.status_code == 200
    updated_data = put_res.json()
    assert updated_data["title"] == "Updated Title"
    assert updated_data["trigger_type"] == "daily"
    assert updated_data["actions"][0]["action_type"] == "move_files"


@pytest.mark.asyncio
async def test_partial_update_workflow(client: AsyncClient):
    token = await get_auth_token(client, "patch_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = await client.post("/api/workflows", json={
        "title": "Active Workflow",
        "trigger_type": "manual",
        "actions": [{"action_type": "git_commit", "params": {"message": "initial"}}]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    patch_res = await client.patch(f"/api/workflows/{wf_id}", json={"is_active": False}, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["is_active"] is False
    assert patch_res.json()["title"] == "Active Workflow"


@pytest.mark.asyncio
async def test_delete_workflow(client: AsyncClient):
    token = await get_auth_token(client, "delete_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    create_res = await client.post("/api/workflows", json={
        "title": "ToDelete",
        "trigger_type": "manual",
        "actions": [{"action_type": "delete_files", "params": {"pattern": "*.tmp"}}]
    }, headers=headers)
    wf_id = create_res.json()["id"]

    del_res = await client.delete(f"/api/workflows/{wf_id}", headers=headers)
    assert del_res.status_code == 204

    get_res = await client.get(f"/api/workflows/{wf_id}", headers=headers)
    assert get_res.status_code == 404


@pytest.mark.asyncio
async def test_workflow_ownership_isolation(client: AsyncClient):
    token_user1 = await get_auth_token(client, "user1@autoflow.org")
    token_user2 = await get_auth_token(client, "user2@autoflow.org")

    create_res = await client.post("/api/workflows", json={
        "title": "User1 Secret Workflow",
        "trigger_type": "manual",
        "actions": [{"action_type": "create_folders", "params": {"path": "/secret"}}]
    }, headers={"Authorization": f"Bearer {token_user1}"})
    wf_id = create_res.json()["id"]

    # User 2 tries to fetch User 1's workflow -> 404
    get_res = await client.get(f"/api/workflows/{wf_id}", headers={"Authorization": f"Bearer {token_user2}"})
    assert get_res.status_code == 404


@pytest.mark.asyncio
async def test_list_workflows_with_search(client: AsyncClient):
    token = await get_auth_token(client, "search_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    await client.post("/api/workflows", json={
        "title": "PDF Merge Monthly Report",
        "trigger_type": "monthly",
        "actions": [{"action_type": "merge_pdfs", "params": {}}]
    }, headers=headers)

    await client.post("/api/workflows", json={
        "title": "Clean Temp Files",
        "trigger_type": "daily",
        "actions": [{"action_type": "delete_files", "params": {}}]
    }, headers=headers)

    res = await client.get("/api/workflows?search=PDF", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "PDF Merge Monthly Report"


@pytest.mark.asyncio
async def test_create_workflow_validation(client: AsyncClient):
    token = await get_auth_token(client, "val_wf@autoflow.org")
    headers = {"Authorization": f"Bearer {token}"}

    # Missing actions -> HTTP 422
    res = await client.post("/api/workflows", json={
        "title": "No Actions Workflow",
        "trigger_type": "manual",
        "actions": []
    }, headers=headers)
    assert res.status_code == 422
