import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer test-token"}


async def register_and_login(client: AsyncClient):
    await client.post("/api/auth/register", json={
        "email": "analytics@test.com",
        "password": "testpass123",
        "full_name": "Analytics Tester"
    })
    login_res = await client.post("/api/auth/login", json={
        "email": "analytics@test.com",
        "password": "testpass123"
    })
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_analytics_overview_unauthenticated(client):
    """Analytics endpoint requires authentication."""
    res = await client.get("/api/analytics/overview")
    assert res.status_code in [401, 403]


@pytest.mark.asyncio
async def test_analytics_overview_empty(client):
    """Analytics should return zeroed metrics when there are no workflows or executions."""
    headers = await register_and_login(client)
    res = await client.get("/api/analytics/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["workflows"]["total"] == 0
    assert data["workflows"]["active"] == 0
    assert data["executions"]["total"] == 0
    assert data["executions"]["success_rate"] == 0
    assert data["prompts"]["total_parsed"] == 0
    assert data["top_actions"] == {}


@pytest.mark.asyncio
async def test_analytics_overview_with_workflows(client):
    """Analytics should reflect created workflows."""
    headers = await register_and_login(client)

    # Create a workflow
    wf_payload = {
        "title": "Test Workflow for Analytics",
        "description": "Testing analytics",
        "trigger_type": "daily",
        "trigger_config": {"time": "09:00"},
        "actions": [
            {"action_type": "create_folders", "params": {"paths": ["/tmp/analytics_test"]}, "order": 0}
        ]
    }
    create_res = await client.post("/api/workflows", json=wf_payload, headers=headers)
    assert create_res.status_code == 201

    res = await client.get("/api/analytics/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["workflows"]["total"] == 1
    assert data["workflows"]["active"] == 1
    assert data["workflows"]["trigger_breakdown"]["daily"] == 1
    assert data["top_actions"]["create_folders"] == 1


@pytest.mark.asyncio
async def test_analytics_overview_with_execution(client):
    """Analytics should reflect executed workflows."""
    headers = await register_and_login(client)

    # Create a workflow with create_folders action
    wf_payload = {
        "title": "Executable Analytics Workflow",
        "description": "Testing analytics execution tracking",
        "trigger_type": "manual",
        "trigger_config": {},
        "actions": [
            {"action_type": "create_folders", "params": {"paths": ["/tmp/analytics_exec_test"]}, "order": 0}
        ]
    }
    create_res = await client.post("/api/workflows", json=wf_payload, headers=headers)
    assert create_res.status_code == 201
    wf_id = create_res.json()["id"]

    # Execute the workflow
    exec_res = await client.post(f"/api/workflows/{wf_id}/execute", headers=headers)
    assert exec_res.status_code == 200

    # Check analytics
    res = await client.get("/api/analytics/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["executions"]["total"] >= 1
    assert data["executions"]["success_rate"] >= 0
    assert len(data["executions"]["recent"]) >= 1

    first_recent = data["executions"]["recent"][0]
    assert first_recent["workflow_id"] == wf_id
    assert first_recent["status"] in ["success", "failed"]
    assert "by_status" in data["executions"]


@pytest.mark.asyncio
async def test_analytics_trigger_breakdown_multiple(client):
    """Analytics trigger_breakdown should count each trigger type correctly."""
    headers = await register_and_login(client)

    # Create multiple workflows with different triggers
    for trigger in ["manual", "daily", "weekly"]:
        payload = {
            "title": f"Workflow {trigger}",
            "description": f"Trigger type {trigger}",
            "trigger_type": trigger,
            "trigger_config": {"time": "10:00"},
            "actions": [{"action_type": "create_folders", "params": {"paths": ["/tmp/t"]}, "order": 0}]
        }
        res = await client.post("/api/workflows", json=payload, headers=headers)
        assert res.status_code == 201

    res = await client.get("/api/analytics/overview", headers=headers)
    data = res.json()

    assert data["workflows"]["total"] == 3
    assert data["workflows"]["trigger_breakdown"]["manual"] == 1
    assert data["workflows"]["trigger_breakdown"]["daily"] == 1
    assert data["workflows"]["trigger_breakdown"]["weekly"] == 1
