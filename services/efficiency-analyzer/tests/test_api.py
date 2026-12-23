"""FastAPI TestClient tests for the Efficiency Analyzer service."""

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
    assert data["service"] == "efficiency-analyzer"


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["endpoints"]["analyze"] == "/api/v1/analyze"


def test_nested_loops_quadratic():
    code = """def find_duplicates(arr):
    duplicates = []
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if arr[i] == arr[j]:
                duplicates.append(arr[i])
    return duplicates
"""
    response = client.post("/api/v1/analyze", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["current_time_complexity"]["notation"] == "O(n²)"
    assert data["target_time_complexity"] == "O(n)"
    pattern_types = {p["pattern_type"] for p in data["inefficient_patterns"]}
    assert "nested_loops" in pattern_types
    assert len(data["optimization_strategies"]) >= 1
    assert 0 <= data["overall_score"] <= 100


def test_recursive_fibonacci_exponential():
    code = """def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)
"""
    response = client.post("/api/v1/analyze", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["current_time_complexity"]["notation"] == "O(2^n)"
    assert data["target_time_complexity"] == "O(n)"
    assert data["current_space_complexity"]["notation"] == "O(n)"
    pattern_types = {p["pattern_type"] for p in data["inefficient_patterns"]}
    assert "redundant_recursion" in pattern_types


def test_memoized_fibonacci_linear():
    code = """from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)
"""
    response = client.post("/api/v1/analyze", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["current_time_complexity"]["notation"] == "O(n)"
    pattern_types = {p["pattern_type"] for p in data["inefficient_patterns"]}
    assert "redundant_recursion" not in pattern_types


def test_numeric_accumulation_not_flagged_as_string_concat():
    code = """def sum_items(nums):
    total = 0
    for n in nums:
        total += n
    return total
"""
    response = client.post("/api/v1/analyze", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert data["current_time_complexity"]["notation"] == "O(n)"
    pattern_types = {p["pattern_type"] for p in data["inefficient_patterns"]}
    assert "string_concatenation_in_loop" not in pattern_types


def test_string_concatenation_in_loop_detected():
    code = """def build_string(items):
    result = ""
    for item in items:
        result += str(item)
    return result
"""
    response = client.post("/api/v1/analyze", json={"language": "python", "code": code})
    assert response.status_code == 200
    data = response.json()
    pattern_types = {p["pattern_type"] for p in data["inefficient_patterns"]}
    assert "string_concatenation_in_loop" in pattern_types


def test_non_python_fallback_message():
    code = "int main() { return 0; }"
    response = client.post("/api/v1/analyze", json={"language": "cpp", "code": code})
    assert response.status_code == 200
    data = response.json()
    assert any("Python only" in f for f in data["current_time_complexity"]["factors"])


def test_invalid_language_rejected():
    response = client.post("/api/v1/analyze", json={"language": "go", "code": "package main"})
    assert response.status_code == 422


def test_empty_code_rejected():
    response = client.post("/api/v1/analyze", json={"language": "python", "code": ""})
    assert response.status_code == 422
