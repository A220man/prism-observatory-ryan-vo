# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

agent-runs

## Roadmap

### project-skeleton — FastAPI + React Project Skeleton with Health Check

Status: done

Acceptance:
- Backend FastAPI app starts and responds to /healthz
- Frontend Vite React app builds and serves
- Docker Compose brings up both services
- Basic pytest and vitest test suites pass

Implementation: `backend/app/main.py`, `backend/app/api/health.py`, `backend/requirements.txt`, `backend/Dockerfile`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/index.css`, `frontend/index.html`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yaml`

Tests: `backend/tests/test_health.py`, `frontend/tests/App.test.tsx`

### agent-management — Agent CRUD and Listing

Status: done

Acceptance:
- Create, read, update, delete agents via API
- List agents with pagination and filtering
- Frontend dashboard shows agent list with actions

Implementation: `backend/app/models/agent.py`, `backend/app/services/agent_service.py`, `backend/app/api/agents.py`, `backend/app/main.py`, `backend/tests/test_agents.py`, `frontend/src/types/agent.ts`, `frontend/src/services/api.ts`, `frontend/src/components/AgentList.tsx`, `frontend/src/components/AgentList.css`, `frontend/src/components/AgentForm.tsx`, `frontend/src/components/AgentForm.css`, `frontend/src/App.tsx`, `frontend/src/App.css`

Tests: `backend/tests/test_agents.py`, `frontend/tests/App.test.tsx`, `frontend/tests/AgentList.test.tsx`

### agent-runs — Agent Run History and Execution

Status: done

Acceptance:
- Trigger agent runs via API
- View run history with status and logs
- Frontend shows run details and streaming logs

Implementation: `backend/app/models/run.py`, `backend/app/services/run_service.py`, `backend/app/api/runs.py`

Tests: `backend/tests/test_runs.py`

### observability — Metrics and Observability Dashboard

Status: done

Acceptance:
- Collect and display agent performance metrics
- Token usage, latency, success rate charts
- Export metrics as CSV/JSON

Implementation: `backend/app/services/run_service.py`, `backend/app/api/observability.py`, `backend/app/main.py`

Tests: `backend/tests/test_observability.py`

