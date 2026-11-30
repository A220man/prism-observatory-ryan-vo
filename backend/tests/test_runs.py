import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


async def _create_agent(client, name):
    resp = await client.post("/api/agents", json={"name": name})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_run_executes_agent():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        agent_id = await _create_agent(client, "Run Exec Agent")
        response = await client.post(
            "/api/runs", json={"agent_id": agent_id, "command": "echo hi"}
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["agent_id"] == agent_id
        # Triggering a run executes it to a terminal state with logs.
        assert data["status"] == "completed"
        assert data["command"] == "echo hi"
        assert isinstance(data["logs"], list) and len(data["logs"]) >= 1
        assert "id" in data and "created_at" in data


@pytest.mark.asyncio
async def test_create_run_unknown_agent_returns_404():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/runs", json={"agent_id": "does-not-exist"}
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_run():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        agent_id = await _create_agent(client, "Get Run Agent")
        create_resp = await client.post("/api/runs", json={"agent_id": agent_id})
        assert create_resp.status_code == 201
        run_id = create_resp.json()["id"]
        get_resp = await client.get(f"/api/runs/{run_id}")
        assert get_resp.status_code == 200
        run_data = get_resp.json()
        assert run_data["id"] == run_id
        assert run_data["status"] == "completed"


@pytest.mark.asyncio
async def test_list_runs():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        agent_id = await _create_agent(client, "List Run Agent")
        await client.post("/api/runs", json={"agent_id": agent_id})
        await client.post("/api/runs", json={"agent_id": agent_id})
        response = await client.get("/api/runs")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2
        assert len(data["items"]) >= 2

@pytest.mark.asyncio
async def test_update_run():
    """Test that a run's status and logs can be updated via API."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        agent_id = await _create_agent(client, "Update Run Agent")
        create_resp = await client.post("/api/runs", json={"agent_id": agent_id})
        assert create_resp.status_code == 201
        run_id = create_resp.json()["id"]

        # Update the run's status and logs
        update_resp = await client.patch(
            f"/api/runs/{run_id}",
            json={"status": "failed", "logs": ["Old log", "New log"]},
        )
        assert update_resp.status_code == 200, update_resp.text
        data = update_resp.json()
        assert data["status"] == "failed"
        assert data["logs"] == ["Old log", "New log"]

@pytest.mark.asyncio
async def test_delete_run():
    """Test that a run can be deleted via API."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        agent_id = await _create_agent(client, "Delete Run Agent")
        create_resp = await client.post("/api/runs", json={"agent_id": agent_id})
        assert create_resp.status_code == 201
        run_id = create_resp.json()["id"]

        # Delete the run
        delete_resp = await client.delete(f"/api/runs/{run_id}")
        assert delete_resp.status_code == 204, delete_resp.text

        # Verify it's gone
        get_resp = await client.get(f"/api/runs/{run_id}")
        assert get_resp.status_code == 404
