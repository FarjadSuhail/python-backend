# Week 2 — Deferred Session 10 and self-study roadmap

These topics were planned but not implemented or assessed. Examples are suggested future extensions, not claims about the current repository.

## 1. Centralized exception handling
Keep HTTP-specific mapping at the application boundary and domain/service exceptions independent of FastAPI where practical. Register exception handlers once rather than repeating identical try/except blocks in routers.
```python
import httpx
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(httpx.TimeoutException)
async def upstream_timeout(request: Request, exc: httpx.TimeoutException):
    return JSONResponse(status_code=504, content={"detail": "Upstream timeout"})
```
Consider 404 for a missing resource, 502 for appropriate upstream failures, 504 for upstream timeout, 422 for request validation and 500 for unexpected internal failures. Choose mappings according to API semantics. Do not expose secrets or raw internal exceptions. Exception handlers cannot replace an already-started streaming response; use SSE error events where possible.

## 2. Structured logging
Replace debugging prints with Python logging. Configure logging centrally, use module-level loggers, include request IDs, duration, status and safe error context. Avoid API keys, sensitive prompts and personal data. JSON logging requires a suitable formatter/configuration.
```python
import logging
logger = logging.getLogger(__name__)
# Inside an exception handler:
# logger.exception("Upstream generation failed")
```
Use INFO for lifecycle events, WARNING for recoverable problems, ERROR for failures, DEBUG for development details. Track stream completion and cancellation separately.

## 3. Automated testing with pytest
Install development dependencies: `python -m pip install pytest pytest-asyncio httpx`.
- Unit tests: service logic, validation, event formatting.
- Integration tests: routes, request/response contracts, dependency overrides.
- Streaming tests: event order, error without done, cancellation and cleanup.
- End-to-end tests: real server and client to verify incremental delivery and disconnect behavior.

Example route test (assuming existing app and health endpoint):
```python
from fastapi.testclient import TestClient
from app.main import app

def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
```
Using TestClient as a context manager runs lifespan startup and shutdown. In-process clients may buffer streaming responses; do not use them alone to prove real-time delivery.

## 4. Dependency mocking and overrides
Our shared HTTPX client is created in lifespan and retrieved through `Depends(get_http_client)`. FastAPI dependency overrides allow tests to supply a fake client without calling real external APIs. HTTPX MockTransport provides deterministic upstream responses.
```python
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.dependencies import get_http_client

def test_product():
    def handler(request):
        assert request.url.path == "/products/1"
        return httpx.Response(200, json={"id": 1, "title": "Test product",
            "price": 10.0, "category": "test", "rating": 4.5, "stock": 5})

    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            yield client

    app.dependency_overrides[get_http_client] = override
    try:
        with TestClient(app) as client:
            response = client.get("/products/1")
            assert response.status_code == 200
            assert response.json()["title"] == "Test product"
    finally:
        app.dependency_overrides.pop(get_http_client, None)
```
Adapt imports and response fields to your actual repository. Overrides affect FastAPI dependency resolution, not direct calls to the original function. Clean them up after tests.

## 5. Additional production topics to revisit
- Timeouts, retries with exponential backoff and jitter; retry only safe operations, avoid blindly retrying partial streams.
- Concurrency limits using semaphores, connection pool limits and backpressure.
- SSE heartbeats, proxy buffering, unexpected EOF and reconnect policies.
- Authentication, rate limits, CORS and safe configuration using environment variables.
- Ruff, mypy and GitHub Actions running tests on pushes and pull requests.
- Real provider streaming, resource cleanup and token usage accounting.

## Interview prompts
- Why centralize exception handling? Consistent responses, less duplication, clearer service boundaries.
- Why mock external APIs? Deterministic, fast tests without network costs or credentials.
- Unit vs integration vs end-to-end? Isolated logic vs cooperating components vs real system behavior.
- Why lifespan for HTTP clients? Reuse connections and close resources on shutdown.
- Why not create a client in each dependency invocation? It defeats cross-request pooling and requires cleanup.
- Why test streaming separately? Status 200 and a complete buffered body do not prove incremental delivery or cancellation.

## Week 2 closure
Covered: FastAPI routing and Pydantic validation, service architecture, async HTTPX, lifespan and connection pooling, Depends, asyncio.gather, generators, StreamingResponse, SSE, JSON events, streaming errors and cancellation. Session 10 is deferred by choice. Final SSE integration checks remain unverified. No claim of production readiness or independent repository verification is made.
