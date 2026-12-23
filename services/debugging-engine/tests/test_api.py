"""FastAPI TestClient tests for the Debugging Engine service."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "debugging-engine"


def test_debug_valid_python():
    code = """def add(a, b):
    return a + b

result = add(2, 3)
"""
    response = client.post("/api/v1/debug", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["has_errors"] is False
    assert data["syntax_errors"] == []
    assert data["execution_flow"]["entry_point"] == "module_level"
    assert any(f["name"] == "add" for f in data["execution_flow"]["functions"])
    assert data["analysis_time_ms"] >= 0


def test_debug_python_syntax_error():
    code = """def broken():
    return "unterminated
"""
    response = client.post("/api/v1/debug", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["has_errors"] is True
    assert len(data["syntax_errors"]) >= 1
    assert len(data["root_causes"]) >= 1
    assert len(data["explanations"]) >= 1


def test_debug_python_while_loop_warning():
    code = """def spin():
    while True:
        pass
"""
    response = client.post("/api/v1/debug", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["has_errors"] is True
    assert any(err["type"] == "potential_infinite_loop" for err in data["logic_errors"])


def test_debug_cpp_code():
    code = """#include <iostream>
int main() {
    std::cout << "hi" << std::endl;
    return 0;
}
"""
    response = client.post("/api/v1/debug", json={"language": "cpp", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["execution_flow"]["entry_point"] == "main"


def test_debug_java_code():
    code = """public class Hello {
    public static void main(String[] args) {
        System.out.println("hi");
    }
}
"""
    response = client.post("/api/v1/debug", json={"language": "java", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert "execution_flow" in data
    assert len(data["execution_flow"]["functions"]) >= 1


def test_debug_invalid_language():
    response = client.post("/api/v1/debug", json={"language": "ruby", "code": "puts 1"})
    assert response.status_code == 422


def test_debug_whitespace_code_rejected():
    response = client.post("/api/v1/debug", json={"language": "python", "code": "   \n\t  "})
    assert response.status_code == 422
