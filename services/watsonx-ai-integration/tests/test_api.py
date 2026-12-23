"""FastAPI TestClient tests for the watsonx.ai Integration service."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app import handler  # noqa: E402


def _reset_handler(monkeypatch, mock_mode="false", api_key="", project_id=""):
    monkeypatch.setenv("MOCK_MODE", mock_mode)
    monkeypatch.setenv("WATSONX_API_KEY", api_key)
    monkeypatch.setenv("WATSONX_PROJECT_ID", project_id)
    handler.watsonx_client = None
    handler.jobs.clear()
    handler._init_services()
    return TestClient(handler.app)


def test_health_unconfigured(monkeypatch):
    client = _reset_handler(monkeypatch)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["configured"] is False
    assert data["watsonx_connected"] is False
    assert data["mock_mode"] is False


def test_endpoints_return_503_when_unconfigured(monkeypatch):
    client = _reset_handler(monkeypatch)

    gen = client.post(
        "/generate",
        json={
            "problem_description": "Find two numbers that sum to a target value",
            "language": "python",
        },
    )
    assert gen.status_code == 503
    assert gen.json()["error"] == "watsonx_not_configured"
    assert gen.json()["configured"] is False

    ref = client.post(
        "/refactor",
        json={
            "original_code": "def f(a):\n    return a\n",
            "language": "python",
        },
    )
    assert ref.status_code == 503
    assert ref.json()["error"] == "watsonx_not_configured"
    assert ref.json()["configured"] is False

    exp = client.post(
        "/explain",
        json={
            "code": "def f(a):\n    return a\n",
            "language": "python",
        },
    )
    assert exp.status_code == 503
    assert exp.json()["error"] == "watsonx_not_configured"
    assert exp.json()["configured"] is False


def test_configured_without_live_sdk_returns_503(monkeypatch):
    client = _reset_handler(
        monkeypatch,
        mock_mode="false",
        api_key="test-placeholder-key",
        project_id="test-placeholder-project",
    )
    health = client.get("/health").json()
    assert health["configured"] is True
    assert health["watsonx_connected"] is False

    resp = client.post(
        "/generate",
        json={
            "problem_description": "Find two numbers that sum to a target value",
            "language": "python",
        },
    )
    assert resp.status_code == 503
    assert resp.json()["error"] == "watsonx_sdk_not_implemented"


def test_unknown_job_returns_404(monkeypatch):
    client = _reset_handler(monkeypatch)
    response = client.get("/jobs/does_not_exist")
    assert response.status_code == 404


def test_explicit_mock_mode_works(monkeypatch):
    client = _reset_handler(monkeypatch, mock_mode="true")
    health = client.get("/health").json()
    assert health["mock_mode"] is True
    assert health["watsonx_connected"] is False

    gen = client.post(
        "/generate",
        json={
            "problem_description": "Find two numbers in an array that sum to target",
            "language": "python",
        },
    )
    assert gen.status_code == 200
    data = gen.json()
    assert data["status"] == "completed"
    assert data["generated_code"]["language"] == "python"

    ref = client.post(
        "/refactor",
        json={
            "original_code": "def f(arr):\n    return arr\n",
            "language": "python",
            "inefficient_patterns": ["nested_loops"],
        },
    )
    assert ref.status_code == 200
    assert ref.json()["status"] == "completed"

    exp = client.post(
        "/explain",
        json={
            "code": "def f(x):\n    return x * 2\n",
            "language": "python",
        },
    )
    assert exp.status_code == 200
    assert exp.json()["status"] == "completed"
