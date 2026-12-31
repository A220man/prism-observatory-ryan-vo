"""Tests for the observability/metrics features."""

import pytest
from datetime import datetime, UTC, timedelta
from app.services.run_service import run_service, observability, _runs, _run_meta, set_agent_service
from app.services.agent_service import agent_service
from app.models.run import RunCreate, RunStatus
from app.models.agent import AgentCreate


@pytest.fixture(autouse=True)
def cleanup():
    """Clean up agent and run state between tests."""
    yield
    # Clean up all runs after each test
    for run_id in list(_runs.keys()):
        run_service.delete(run_id)
    for agent_id in list(agent_service._agents.keys()):
        agent_service.delete(agent_id)


def setup_agent_service():
    """Set the agent service for run_service to use."""
    set_agent_service(agent_service)


def test_get_metrics_summary_empty():
    """Empty metrics should return zeros."""
    # Ensure agent service is set
    setup_agent_service()
    summary = observability.get_metrics_summary()
    assert summary.total_runs == 0
    assert summary.avg_latency_seconds == 0.0
    assert summary.success_rate == 0.0
    assert summary.total_tokens == 0
    assert summary.runs_by_status == {}


def test_record_and_collect_metrics():
    """Recording run metadata should be reflected in metrics."""
    # Create an agent first
    agent = agent_service.create(AgentCreate(name="test-agent-1"))
    
    # Create a run via the service
    run = run_service.create(RunCreate(agent_id=agent.id))
    
    # Record some metrics
    start = datetime.now(UTC)
    end = start + timedelta(seconds=2.5)
    observability.record_run_meta(
        run.id,
        tokens=150,
        start_time=start,
        end_time=end,
    )
    
    # Also mark as completed with end time
    from app.models.run import RunUpdate
    run_service.update(run.id, RunUpdate(status=RunStatus.COMPLETED))
    
    summary = observability.get_metrics_summary()
    assert summary.total_runs == 1
    assert summary.success_rate == 1.0  # COMPLETED
    assert summary.total_tokens == 150
    assert summary.avg_latency_seconds == 2.5


def test_multiple_runs_aggregation():
    """Multiple runs should aggregate correctly."""
    # Create an agent
    agent = agent_service.create(AgentCreate(name="test-agent"))
    
    # Create two runs
    run1 = run_service.create(RunCreate(agent_id=agent.id))
    run2 = run_service.create(RunCreate(agent_id=agent.id))
    
    # Record metrics for run1
    observability.record_run_meta(
        run1.id,
        tokens=100,
        start_time=datetime.now(UTC),
        end_time=datetime.now(UTC) + timedelta(seconds=1.0),
    )
    # Mark run1 complete
    from app.models.run import RunUpdate
    run_service.update(run1.id, RunUpdate(status=RunStatus.COMPLETED))
    
    # Record metrics for run2 (tokens only, no timing)
    observability.record_run_meta(
        run2.id,
        tokens=200,
    )
    
    summary = observability.get_metrics_summary()
    assert summary.total_runs == 2
    assert summary.total_tokens == 300
    assert summary.success_rate == 0.5  # Only run1 is COMPLETED
    assert summary.runs_by_status.get("completed", 0) == 1
    assert summary.runs_by_status.get("started", 0) == 1


def test_export_metrics_json():
    """JSON export should include summary and per-run details."""
    # Create an agent
    agent = agent_service.create(AgentCreate(name="json-test-agent"))
    
    run = run_service.create(RunCreate(agent_id=agent.id))
    observability.record_run_meta(
        run.id,
        tokens=50,
        start_time=datetime.now(UTC),
        end_time=datetime.now(UTC) + timedelta(seconds=3.0),
    )
    from app.models.run import RunUpdate
    run_service.update(run.id, RunUpdate(status=RunStatus.COMPLETED))
    
    data = observability.export_metrics_json()
    assert "summary" in data
    assert "runs" in data
    assert data["summary"]["total_runs"] == 1
    assert data["summary"]["total_tokens"] == 50
    assert len(data["runs"]) == 1
    run_data = data["runs"][0]
    assert run_data["id"] == run.id
    assert run_data["tokens"] == 50
    assert run_data["latency_seconds"] == 3.0


def test_export_metrics_csv():
    """CSV export should produce valid CSV format."""
    # Create an agent
    agent = agent_service.create(AgentCreate(name="csv-test-agent"))
    
    run = run_service.create(RunCreate(agent_id=agent.id))
    observability.record_run_meta(
        run.id,
        tokens=75,
        start_time=datetime.now(UTC),
        end_time=datetime.now(UTC) + timedelta(seconds=1.5),
    )
    from app.models.run import RunUpdate
    run_service.update(run.id, RunUpdate(status=RunStatus.COMPLETED))
    
    csv_str = observability.export_metrics_csv()
    lines = csv_str.strip().split("\n")
    assert len(lines) == 2  # header + 1 data row
    assert "run_id" in lines[0]
    assert "csv-test-agent" in lines[1]
    assert "75" in lines[1]
    assert "1.5" in lines[1]


def test_empty_export():
    """Export with no runs should produce empty/zero results."""
    csv_str = observability.export_metrics_csv()
    assert csv_str.startswith("run_id,agent_id,status,created_at,tokens,latency_seconds,command")
    
    json_data = observability.export_metrics_json()
    assert json_data["summary"]["total_runs"] == 0
    assert json_data["summary"]["total_tokens"] == 0
def test_export_metrics_json_with_agent_name():
    """JSON export should include agent name alongside agent_id."""
    # Create an agent
    agent = agent_service.create(AgentCreate(name="agent-name-test"))
    
    # Set up agent service for run_service
    setup_agent_service()
    
    run = run_service.create(RunCreate(agent_id=agent.id))
    observability.record_run_meta(
        run.id,
        tokens=50,
        start_time=datetime.now(UTC),
        end_time=datetime.now(UTC) + timedelta(seconds=3.0),
    )
    from app.models.run import RunUpdate
    run_service.update(run.id, RunUpdate(status=RunStatus.COMPLETED))
    
    data = observability.export_metrics_json()
    assert "summary" in data
    assert "runs" in data
    assert data["summary"]["total_runs"] == 1
    assert data["summary"]["total_tokens"] == 50
    assert len(data["runs"]) == 1
    run_data = data["runs"][0]
    assert run_data["id"] == run.id
    assert run_data["tokens"] == 50
    assert run_data["agent_name"] == "agent-name-test", f"Expected agent-name-test, got {run_data.get('agent_name')}"
    # agent_id should match the agent's ID
    assert run_data["agent_id"] == agent.id
