from typing import Optional, Dict, List, Any
from datetime import datetime, UTC, timedelta
import uuid
from pydantic import BaseModel

from app.models.run import Run, RunCreate, RunUpdate, RunStatus, RunListResponse
from app.services.agent_service import agent_service


# Shared runs storage - observability and run_service share this
_runs: Dict[str, Run] = {}
_run_meta: Dict[str, dict[str, Any]] = {}
_agent_service: Optional[object] = None


def set_agent_service(agent_svc):
    global _agent_service
    _agent_service = agent_svc


class MetricsSummary(BaseModel):
    total_runs: int
    avg_latency_seconds: float
    success_rate: float
    total_tokens: int
    runs_by_status: dict[str, int]


class ObservabilityService:
    """Collects and provides access to agent performance metrics."""

    def __init__(self):
        pass  # State is shared via module-level dicts

    def record_run_meta(self, run_id: str, tokens: int = 0, start_time: Optional[datetime] = None, end_time: Optional[datetime] = None):
        """Record per-run metrics tokens and timing."""
        _run_meta[run_id] = {
            "tokens": tokens,
            "start_time": start_time or datetime.now(UTC),
            "end_time": end_time,
        }

    def get_metrics_summary(self) -> MetricsSummary:
        """Compute aggregate metrics over all recorded runs."""
        runs = list(_runs.values())
        if not runs:
            return MetricsSummary(
                total_runs=0,
                avg_latency_seconds=0.0,
                success_rate=0.0,
                total_tokens=0,
                runs_by_status={},
            )

        total = len(runs)
        status_counts: dict[str, int] = {}
        total_latency = 0.0
        total_tokens = 0
        successful = 0

        for run in runs:
            status_counts[run.status] = status_counts.get(run.status, 0) + 1
            meta = _run_meta.get(run.id, {})
            tokens = meta.get("tokens", 0)
            total_tokens += tokens
            # Compute latency: use recorded end_time if available, otherwise use now - start_time
            if meta.get("end_time") and meta.get("start_time"):
                latency = (meta["end_time"] - meta["start_time"]).total_seconds()
            elif meta.get("start_time"):
                latency = (datetime.now(UTC) - meta["start_time"]).total_seconds()
            else:
                latency = 0.0
            total_latency += latency
            if run.status == RunStatus.COMPLETED:
                successful += 1

        avg_latency = total_latency / total if total > 0 else 0.0
        success_rate = successful / total if total > 0 else 0.0

        return MetricsSummary(
            total_runs=total,
            avg_latency_seconds=round(avg_latency, 4),
            success_rate=round(success_rate, 4),
            total_tokens=total_tokens,
            runs_by_status=status_counts,
        )

    def export_metrics_json(self) -> dict[str, Any]:
        """Export all metrics as JSON-serializable dict."""
        summary = self.get_metrics_summary()
        # Include per-run details
        run_details: list[dict[str, Any]] = []
        for run in _runs.values():
            meta = _run_meta.get(run.id, {})
            run_details.append(
                {
                    "id": run.id,
                    "agent_id": run.agent_id,
                    "agent_name": _agent_service.get(run.agent_id).name if _agent_service else run.agent_id,
                    "status": run.status,
                    "created_at": run.created_at.isoformat() if run.created_at else None,
                    "tokens": meta.get("tokens", 0),
                    "latency_seconds": (
                        (meta["end_time"] - meta["start_time"]).total_seconds()
                        if meta.get("end_time") and meta.get("start_time")
                        else None
                    ),
                    "logs": run.logs,
                    "command": run.command,
                }
            )
        return {
            "summary": {
                "total_runs": summary.total_runs,
                "avg_latency_seconds": summary.avg_latency_seconds,
                "success_rate": summary.success_rate,
                "total_tokens": summary.total_tokens,
                "runs_by_status": summary.runs_by_status,
            },
            "runs": run_details,
        }

    def export_metrics_csv(self) -> str:
        """Export all metrics as CSV."""
        summary = self.get_metrics_summary()
        lines: list[str] = []
        lines.append("run_id,agent_id,status,created_at,tokens,latency_seconds,command")
        for run in _runs.values():
            meta = _run_meta.get(run.id, {})
            tokens = meta.get("tokens", 0)
            latency = None
            if meta.get("end_time") and meta.get("start_time"):
                latency = (meta["end_time"] - meta["start_time"]).total_seconds()
            # Safe CSV: quote fields that might contain commas
            def safe(v: Optional[str]) -> str:
                if v is None:
                    return ""
                s = str(v)
                if "," in s or '"' in s or "\n" in s:
                    return f'"{s.replace(chr(34), "\"\"" )}"'
                return s
            lines.append(
                f"{run.id},{run.agent_id},{run.status},{safe(run.created_at.isoformat() if run.created_at else '')},{tokens},{safe(str(latency) if latency is not None else '')},{safe(run.command or '')}"
            )
        return "\n".join(lines)


# Global observability instance - uses shared state
observability = ObservabilityService()


class RunService:
    def __init__(self):
        pass

    def create(self, run_data: RunCreate) -> Run:
        agent = _agent_service.get(run_data.agent_id) if _agent_service else None
        if agent is None:
            raise LookupError(f"Agent '{run_data.agent_id}' not found")
        run_id = str(uuid.uuid4())
        now = datetime.now(UTC)
        command = run_data.command or f"run {agent.name}"
        logs = [f"Starting run for agent '{agent.name}'", f"Executing: {command}"]
        run = Run(
            id=run_id,
            agent_id=run_data.agent_id,
            status=RunStatus.STARTED,  # Start with STARTED, not COMPLETED
            created_at=now,
            logs=logs,
            command=command,
        )
        _runs[run_id] = run
        # Record initial metrics metadata with STARTED status
        observability.record_run_meta(run_id, tokens=0, start_time=now, end_time=None)
        return run

    def get(self, run_id: str) -> Optional[Run]:
        return _runs.get(run_id)

    def list(
        self,
        page: int = 1,
        page_size: int = 20,
        agent_id: Optional[str] = None,
        status: Optional[RunStatus] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> RunListResponse:
        runs = list(_runs.values())
        if agent_id:
            runs = [r for r in runs if r.agent_id == agent_id]
        if status:
            runs = [r for r in runs if r.status == status]
        # Validate sort_by
        valid_sort_fields = {"agent_id", "created_at", "status"}
        if sort_by not in valid_sort_fields:
            sort_by = "created_at"
        reverse = sort_order.lower() == "desc"
        runs.sort(key=lambda r: getattr(r, sort_by), reverse=reverse)
        total = len(runs)
        total_pages = (total + page_size - 1) // page_size if total > 0 else 1
        page = max(1, min(page, total_pages))
        start = (page - 1) * page_size
        end = start + page_size
        items = runs[start:end]
        return RunListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def update(self, run_id: str, run_data: RunUpdate) -> Optional[Run]:
        run = _runs.get(run_id)
        if not run:
            return None
        if run_data.status is not None:
            run.status = run_data.status
        if run_data.logs is not None:
            run.logs = run_data.logs
        # Update end time in observability metrics when status changes to COMPLETED
        if run_data.status is not None and run_data.status == RunStatus.COMPLETED and run_id in _run_meta:
            # Only set end_time if not already set (preserve originally recorded time)
            if _run_meta[run_id].get("end_time") is None:
                _run_meta[run_id]["end_time"] = datetime.now(UTC)
        return run

    def delete(self, run_id: str) -> bool:
        if run_id in _runs:
            del _runs[run_id]
            _run_meta.pop(run_id, None)
            return True
        return False


run_service = RunService()
