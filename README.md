# Algorithmic Debugging & Efficiency Coach

A four-service FastAPI project for static code analysis, Big-O complexity estimation, and optional IBM watsonx integration.

## What Works Offline vs. Requires IBM watsonx

| Service | Port | Offline Behavior | External Credentials |
|---------|------|------------------|----------------------|
| `debugging-engine` | 8001 | Works fully offline. Parses Python via `ast`, C++/Java via `tree-sitter` (with regex fallback). Runs `pylint`/`clang++`/`javac` only if installed on `PATH`. | None |
| `efficiency-analyzer` | 8002 | Works fully offline. Python AST time/space complexity estimation, inefficient pattern detection, and template optimization suggestions. | None |
| `watsonx-ai-integration` | 8003 | Starts cleanly without credentials. `/health` reports `configured: false`. `/generate`, `/refactor`, and `/explain` return HTTP `503` (`watsonx_not_configured`). Optional `MOCK_MODE=true` enables synthetic demo responses. | `WATSONX_API_KEY`, `WATSONX_PROJECT_ID` (live SDK invocation is not yet wired up) |
| `watsonx-orchestrate-integration` | 8004 | Starts cleanly without credentials. `/health` reports `configured: false`. `/workflow/trigger` returns HTTP `503` (`watsonx_not_configured`). Optional `ORCHESTRATE_MOCK_MODE=true` enables synthetic workflow execution. | `ORCHESTRATE_API_KEY` |

## Repository Structure

```text
Algorithmic-Debugging-Efficiency-Coach/
├── services/
│   ├── debugging-engine/                 # Port 8001
│   ├── efficiency-analyzer/              # Port 8002
│   ├── watsonx-ai-integration/           # Port 8003
│   └── watsonx-orchestrate-integration/  # Port 8004
├── demo/
│   ├── cli-demo/                         # Interactive CLI client
│   └── test-cases/                       # Legacy live-server unittest scripts + samples
├── docs/                                 # Architecture, guides, and exported reports
├── .github/workflows/ci.yml              # GitHub Actions pytest & compose validation
├── docker-compose.yml                    # Local multi-service stack
└── .env.example                          # Placeholder environment variables
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (optional)

### 1. Clone and configure

```bash
git clone https://github.com/Sarthak23Deodhar/Algorithmic-Debugging-Efficiency-Coach.git
cd Algorithmic-Debugging-Efficiency-Coach
cp .env.example .env
```

Edit `.env` only if you want to supply IBM watsonx credentials or opt into synthetic mock mode (`MOCK_MODE=true` / `ORCHESTRATE_MOCK_MODE=true`).

### 2a. Run with Docker Compose

```bash
docker compose up --build
```

### 2b. Run services individually

Each service has its own `app` package, so run each one from its own directory:

```bash
# Debugging Engine (8001)
cd services/debugging-engine
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001

# Efficiency Analyzer (8002)
cd services/efficiency-analyzer
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8002

# watsonx.ai Integration (8003)
cd services/watsonx-ai-integration
pip install -r requirements.txt
python -m app.handler

# watsonx Orchestrate Integration (8004)
cd services/watsonx-orchestrate-integration
pip install -r requirements.txt
python -m app.handler
```

### 3. Verify health endpoints

```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

## API Quick Examples

### Debugging Engine (`POST http://localhost:8001/api/v1/debug`)

```bash
curl -X POST http://localhost:8001/api/v1/debug \
  -H "Content-Type: application/json" \
  -d '{"language": "python", "code": "def broken():\n    return \"oops\n"}'
```

### Efficiency Analyzer (`POST http://localhost:8002/api/v1/analyze`)

```bash
curl -X POST http://localhost:8002/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"language": "python", "code": "def dup(a):\n    for i in range(len(a)):\n        for j in range(i+1, len(a)):\n            if a[i] == a[j]: return True\n    return False\n"}'
```

### CLI Demo

```bash
cd demo/cli-demo
pip install -r requirements.txt
python app.py
```

## Running Tests

Each service includes FastAPI `TestClient` tests under `services/<name>/tests/`. Because each service exposes a top-level `app` module, run `pytest` per service directory:

```bash
for svc in debugging-engine efficiency-analyzer watsonx-ai-integration watsonx-orchestrate-integration; do
  (cd "services/$svc" && pytest tests -v)
done
```

On Windows PowerShell:

```powershell
foreach ($svc in @("debugging-engine", "efficiency-analyzer", "watsonx-ai-integration", "watsonx-orchestrate-integration")) {
  Push-Location "services/$svc"
  pytest tests -v
  Pop-Location
}
```

## Known Limitations

- **Live IBM watsonx.ai SDK generation is not yet implemented**: even when `WATSONX_API_KEY` and `WATSONX_PROJECT_ID` are set, `/generate`, `/refactor`, and `/explain` return HTTP `503` (`watsonx_sdk_not_implemented`) rather than silently falling back to fake output. Set `MOCK_MODE=true` explicitly for offline demo responses.
- **Efficiency analysis is Python-only**: C++ and Java inputs to `efficiency-analyzer` receive a basic fallback estimate (`O(n)` / `O(1)`) noting that AST analysis is Python-only.
- **Debugging logic checks are heuristic**: `debugging-engine` relies on `ast`/`tree-sitter` syntax checks, optional external linters (`pylint`, `clang++`, `javac`), and simple rules (for example, flagging `while` loops as potential infinite loops).
- **Orchestrate real API integrations are placeholders**: Jira/GitHub ticketing and live Orchestrate calls are not implemented yet; when unconfigured, `/workflow/trigger` returns HTTP `503` unless `ORCHESTRATE_MOCK_MODE=true` is explicitly enabled.
- **Legacy demo test scripts**: `demo/test-cases/test_*.py` are older live-server `unittest` scripts that reference outdated endpoint paths and response schemas; CI runs `services/*/tests/` instead.
- **No persistence or auth layer**: job tracking in the watsonx services is in-memory and CORS is permissive for local development.

## Documentation

Historical design and reference docs live under [`docs/`](docs/):

- [Getting Started Guide](docs/GETTING_STARTED.md)
- [API Reference](docs/API_REFERENCE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Project Summary](docs/PROJECT_SUMMARY.md)
- [Project Documentation](docs/Project%20Documentation.md)
- [Combined BOB Report](docs/Combined_BOB_Report.md)

Note: some archived docs reflect the original IBM Bob export and describe planned features (e.g., API Gateway, PostgreSQL, Redis, live watsonx calls) rather than what is currently implemented in code.

## License

MIT License. See [LICENSE](LICENSE).
