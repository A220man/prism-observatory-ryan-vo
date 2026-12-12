from fastapi import APIRouter, Query
from typing import Optional

from app.services.run_service import run_service, observability


router = APIRouter(prefix="/observability", tags=["observability"])


@router.get("/metrics", summary="Get agent performance metrics summary")
async def get_metrics_summary():
    """Return aggregate metrics: total runs, avg latency, success rate, token usage, runs by status."""
    summary = observability.get_metrics_summary()
    return {
        "total_runs": summary.total_runs,
        "avg_latency_seconds": summary.avg_latency_seconds,
        "success_rate": summary.success_rate,
        "total_tokens": summary.total_tokens,
        "runs_by_status": summary.runs_by_status,
    }


@router.get("/metrics/export", summary="Export metrics as JSON or CSV")
async def export_metrics(
    format: str = Query("json", regex="^(json|csv)$", description="Export format: json or csv")
):
    """Export all agent performance metrics in the requested format."""
    if format == "json":
        return observability.export_metrics_json()
    return observability.export_metrics_csv()
