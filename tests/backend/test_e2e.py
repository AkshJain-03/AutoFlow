import pytest
from httpx import AsyncClient
from app.scheduler import workflow_scheduler


async def get_authenticated_client_headers(client: AsyncClient, email: str, name: str):
    await client.post("/api/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": name
    })
    res = await client.post("/api/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_full_user_journey(client: AsyncClient):
    """
    End-to-End User Journey:
    1. Register & Login
    2. Create Workflow with file actions
    3. Execute Workflow & verify Execution record
    4. Fetch Execution History & Detail
    5. Check Analytics Overview
    6. Delete Workflow
    """
    headers = await get_authenticated_client_headers(client, "e2e_user@example.com", "E2E User")

    # 1. Verify User Profile
    me_res = await client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "e2e_user@example.com"

    # 2. Create Workflow
    wf_payload = {
        "title": "E2E Folder Automation",
        "description": "Create automated test folder",
        "trigger_type": "manual",
        "trigger_config": {},
        "actions": [
            {
                "action_type": "create_folders",
                "params": {"paths": ["/tmp/e2e_test_dir"]},
                "order": 0
            }
        ]
    }
    create_res = await client.post("/api/workflows", json=wf_payload, headers=headers)
    assert create_res.status_code == 201
    wf_data = create_res.json()
    wf_id = wf_data["id"]
    assert wf_data["title"] == "E2E Folder Automation"

    # 3. Execute Workflow
    exec_res = await client.post(f"/api/workflows/{wf_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    exec_data = exec_res.json()
    assert exec_data["workflow_id"] == wf_id
    assert exec_data["status"] in ["success", "failed"]

    # 4. Fetch Execution History
    history_res = await client.get(f"/api/workflows/{wf_id}/executions", headers=headers)
    assert history_res.status_code == 200
    assert history_res.json()["total"] >= 1

    exec_id = exec_data["id"]
    detail_res = await client.get(f"/api/executions/{exec_id}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == exec_id

    # 5. Check Analytics Overview
    analytics_res = await client.get("/api/analytics/overview", headers=headers)
    assert analytics_res.status_code == 200
    analytics_data = analytics_res.json()
    assert analytics_data["workflows"]["total"] == 1
    assert analytics_data["executions"]["total"] >= 1

    # 6. Delete Workflow
    del_res = await client.delete(f"/api/workflows/{wf_id}", headers=headers)
    assert del_res.status_code == 204


@pytest.mark.asyncio
async def test_multiple_users_isolation(client: AsyncClient):
    """
    Ensure complete data isolation between multiple users.
    User A and User B cannot see or manipulate each other's workflows or analytics.
    """
    headers_a = await get_authenticated_client_headers(client, "usera@example.com", "User A")
    headers_b = await get_authenticated_client_headers(client, "userb@example.com", "User B")

    # User A creates a workflow
    wf_a_res = await client.post("/api/workflows", json={
        "title": "User A Private Workflow",
        "description": "Private to A",
        "trigger_type": "manual",
        "trigger_config": {},
        "actions": [{"action_type": "create_folders", "params": {"paths": ["/tmp/a"]}, "order": 0}]
    }, headers=headers_a)
    assert wf_a_res.status_code == 201
    wf_a_id = wf_a_res.json()["id"]

    # User B lists workflows -> should see 0 items
    list_b = await client.get("/api/workflows", headers=headers_b)
    assert list_b.json()["total"] == 0

    # User B attempts to access User A's workflow -> 404
    get_b = await client.get(f"/api/workflows/{wf_a_id}", headers=headers_b)
    assert get_b.status_code == 404

    # User B attempts to delete User A's workflow -> 404
    del_b = await client.delete(f"/api/workflows/{wf_a_id}", headers=headers_b)
    assert del_b.status_code == 404

    # Analytics for User B shows 0 workflows
    analytics_b = await client.get("/api/analytics/overview", headers=headers_b)
    assert analytics_b.json()["workflows"]["total"] == 0


@pytest.mark.asyncio
async def test_workflow_lifecycle_with_scheduler(client: AsyncClient):
    """
    Verify scheduler job lifecycle:
    Creation of scheduled workflow -> job registered
    Partial update deactivation -> job removed
    Partial update reactivation -> job re-registered
    Delete workflow -> job removed
    """
    headers = await get_authenticated_client_headers(client, "sched_user@example.com", "Sched User")
    await workflow_scheduler.start()

    # Create scheduled workflow (daily)
    wf_res = await client.post("/api/workflows", json={
        "title": "Scheduled Daily Sync",
        "description": "Runs daily at 08:00",
        "trigger_type": "daily",
        "trigger_config": {"time": "08:00"},
        "actions": [{"action_type": "create_folders", "params": {"paths": ["/tmp/sched"]}, "order": 0}]
    }, headers=headers)
    assert wf_res.status_code == 201
    wf_id = wf_res.json()["id"]

    # Verify job registered in scheduler
    job = workflow_scheduler.scheduler.get_job(f"workflow_{wf_id}")
    assert job is not None

    # Deactivate workflow
    patch_res = await client.patch(f"/api/workflows/{wf_id}", json={"is_active": False}, headers=headers)
    assert patch_res.status_code == 200
    assert workflow_scheduler.scheduler.get_job(f"workflow_{wf_id}") is None

    # Reactivate workflow
    patch_res2 = await client.patch(f"/api/workflows/{wf_id}", json={"is_active": True}, headers=headers)
    assert patch_res2.status_code == 200
    assert workflow_scheduler.scheduler.get_job(f"workflow_{wf_id}") is not None

    # Delete workflow
    await client.delete(f"/api/workflows/{wf_id}", headers=headers)
    assert workflow_scheduler.scheduler.get_job(f"workflow_{wf_id}") is None

    if workflow_scheduler.scheduler.running:
        await workflow_scheduler.shutdown()
