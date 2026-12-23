"""FastAPI TestClient tests for the watsonx Orchestrate Integration service."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app import handler  # noqa: E402
from app.services.documentation import DocumentationService  # noqa: E402
from app.services.learning_path import LearningPathService  # noqa: E402
from app.services.orchestrate_client import OrchestrateClient  # noqa: E402
from app.services.ticketing import TicketingService  # noqa: E402
from app.workflows.developer_growth import DeveloperGrowthWorkflow  # noqa: E402
from app.workflows.optimization import OptimizationWorkflow  # noqa: E402
from app.workflows.post_analysis import PostAnalysisWorkflow  # noqa: E402


def _configure(monkeypatch, mock_mode: bool = False, api_key: str = ""):
    monkeypatch.setenv("ORCHESTRATE_MOCK_MODE", "true" if mock_mode else "false")
    monkeypatch.setenv("ORCHESTRATE_API_KEY", api_key)
    handler.active_jobs.clear()
    orch = OrchestrateClient(api_key=api_key, mock_mode=mock_mode)
    docs = DocumentationService(mock_mode=mock_mode)
    tickets = TicketingService(mock_mode=mock_mode)
    learning = LearningPathService(mock_mode=mock_mode)
    monkeypatch.setattr(handler, "orchestrate_client", orch)
    monkeypatch.setattr(handler, "doc_service", docs)
    monkeypatch.setattr(handler, "ticket_service", tickets)
    monkeypatch.setattr(handler, "learning_service", learning)
    monkeypatch.setattr(
        handler, "post_analysis_workflow", PostAnalysisWorkflow(orch, docs, tickets)
    )
    monkeypatch.setattr(
        handler, "optimization_workflow", OptimizationWorkflow(orch, docs, tickets)
    )
    monkeypatch.setattr(
        handler, "developer_growth_workflow", DeveloperGrowthWorkflow(orch, learning)
    )
    return TestClient(handler.app)


def test_health_unconfigured(monkeypatch):
    client = _configure(monkeypatch, mock_mode=False, api_key="")
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["configured"] is False
    assert data["orchestrate_connected"] is False
    assert data["mock_mode"] is False


def test_trigger_workflow_returns_503_when_unconfigured(monkeypatch):
    client = _configure(monkeypatch, mock_mode=False, api_key="")
    response = client.post(
        "/workflow/trigger",
        json={
            "workflow_type": "post_analysis",
            "analysis_results": {"file_path": "src/main.py", "issues": ["nested loop"]},
            "developer_id": "dev1",
            "project_id": "proj1",
        },
    )
    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "watsonx_not_configured"
    assert data["configured"] is False


def test_unknown_job_status_returns_404(monkeypatch):
    client = _configure(monkeypatch, mock_mode=False, api_key="")
    response = client.get("/workflow/status/job_missing")
    assert response.status_code == 404


def test_webhook_accepts_event(monkeypatch):
    client = _configure(monkeypatch, mock_mode=False, api_key="")
    response = client.post(
        "/webhook",
        json={
            "event_type": "ticket_created",
            "payload": {"ticket_id": "PROJ-1"},
            "source": "jira",
            "timestamp": "2026-01-01T00:00:00Z",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "received"


def test_explicit_mock_mode_executes_workflow(monkeypatch):
    client = _configure(monkeypatch, mock_mode=True, api_key="")
    health = client.get("/health").json()
    assert health["mock_mode"] is True
    assert health["orchestrate_connected"] is False

    trigger = client.post(
        "/workflow/trigger",
        json={
            "workflow_type": "post_analysis",
            "analysis_results": {
                "file_path": "src/sort.py",
                "complexity": {"time_complexity": "O(n^2)", "space_complexity": "O(1)"},
                "issues": ["nested loops"],
            },
            "developer_id": "dev1",
            "project_id": "proj1",
        },
    )
    assert trigger.status_code == 200
    job_id = trigger.json()["job_id"]

    status_resp = client.get(f"/workflow/status/{job_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "completed"
    assert len(status_resp.json()["actions_completed"]) >= 1
