# Week 2 — FastAPI Depends() and Dependency Injection

## 1. Dependency injection

Dependency injection means supplying a function with the resources it needs rather than having it create or retrieve those resources itself. FastAPI's `Depends()` resolves dependencies automatically before calling an endpoint.

```python
client: httpx.AsyncClient = Depends(get_http_client)
```

Pass the function reference (`get_http_client`), not a function call (`get_http_client()`). FastAPI calls the dependency and injects its returned value. `Depends()` does not itself create a singleton, manage a connection pool, or close arbitrary returned objects.

## 2. Request vs HTTP client

`Request` represents the incoming HTTP request; `httpx.AsyncClient` sends outgoing HTTP requests. FastAPI automatically supplies a parameter annotated as `Request`.

| Expression | Meaning |
|---|---|
| `request` | Current incoming request |
| `request.app` | FastAPI application instance |
| `request.app.state` | Application-level storage |
| `request.app.state.http_client` | Previously created shared client |

Each incoming request has its own Request object, but requests within one application worker access the same application state.

## 3. Correct implementation

### app/main.py — resource lifecycle

```python
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=10.0) as client:
        app.state.http_client = client
        yield

app = FastAPI(lifespan=lifespan)
# Keep existing router registrations here.
```

Before `yield`, the client is created. During the application lifespan, it is shared. On shutdown, the context manager closes it. Normally there is one client per worker, not one globally across all worker processes.

### app/dependencies.py — resource retrieval

```python
import httpx
from fastapi import Request

async def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client
```

A regular `def` also works. This function retrieves an existing object; it does not create one.

### app/routers/products.py — dependency declaration

```python
import httpx
from fastapi import APIRouter, Depends
from app.dependencies import get_http_client
from app.schemas.products import ProductResponse
from app.services.product_service import fetch_product

router = APIRouter(prefix="/products", tags=["Products"])

@router.get("/{prod_id}", response_model=ProductResponse)
async def get_product(
    prod_id: int,
    client: httpx.AsyncClient = Depends(get_http_client),
) -> ProductResponse:
    response = await fetch_product(prod_id, client)
    return ProductResponse(id=response["id"], title=response["title"])
```

### app/services/product_service.py — resource usage

```python
import httpx

BASE_URL = "https://dummyjson.com"

async def fetch_product(prod_id: int, client: httpx.AsyncClient) -> dict:
    response = await client.get(f"{BASE_URL}/products/{prod_id}")
    response.raise_for_status()
    return response.json()
```

The service remains independent of FastAPI's dependency system. The router passes the resolved client explicitly.

## 4. Request execution flow

1. Application starts and lifespan creates one client.
2. Incoming GET /products/1 reaches FastAPI.
3. FastAPI resolves `Depends(get_http_client)` and supplies the incoming Request.
4. The dependency retrieves the shared client from app.state.
5. FastAPI calls the endpoint with that client.
6. The endpoint calls the service, which awaits an outgoing HTTP request.
7. The endpoint returns the response; the shared client stays open.
8. Application shutdown closes the client.

## 5. Manual retrieval vs Depends()

Before:

```python
async def get_product(prod_id: int, request: Request):
    client = request.app.state.http_client
    return await fetch_product(prod_id, client)
```

After:

```python
async def get_product(
    prod_id: int,
    client: httpx.AsyncClient = Depends(get_http_client),
):
    return await fetch_product(prod_id, client)
```

Both can use the same shared client and connection pool. The second version declares its dependency rather than knowing where it is stored. A normal helper function could also centralize retrieval; Depends adds automatic resolution, nested dependencies, per-request caching by default, and dependency overrides for testing. It is not inherently a performance improvement.

### Authentication

A dependency such as `get_current_user` can validate credentials and return a user. If it raises an HTTPException, the endpoint does not execute. This resembles Express middleware in some respects, but dependencies can inject returned values directly into endpoint parameters.

### Testing

```python
app.dependency_overrides[get_http_client] = get_mock_client
# Run tests with a replacement dependency.
app.dependency_overrides.clear()
```

This is an illustrative snippet: implement the mock dependency and manage its lifecycle in the actual test. Overrides let tests avoid real external API calls without changing production routers.

## 6. Intentionally flawed implementation

```python
def get_http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient()
```

This creates a new client every time the dependency executes. The clients have separate connection pools and are not explicitly closed. FastAPI does not automatically close an object simply because a dependency returns it.

Assuming 100 incoming requests, one worker, and one dependency resolution per request:

| Behaviour | Shared lifespan client | Flawed dependency |
|---|---:|---:|
| Dependency executions | 100 | 100 |
| Client instances supplied | 1 | 100 |
| Client connection pools | 1 | 100 |
| Cross-request connection reuse possible | Yes | No |
| Explicit lifecycle cleanup | Yes | No |

The flawed version creates 100 new clients in addition to any unused lifespan client that still exists. Connection reuse is possible with a shared pool, not guaranteed for every request.

## 7. Sync vs async dependencies

Both `def` and `async def` are valid for retrieving the shared client. Returning an async object does not require an async function. FastAPI runs regular def dependencies in a thread pool and async def dependencies on the event loop. For a trivial state lookup, async def avoids the thread-pool handoff. Actual asynchronous network I/O uses `await client.get(...)`.

## 8. Three separate concepts

| Concept | Responsibility |
|---|---|
| Lifespan | Create and close shared resources |
| Depends() | Resolve and inject dependencies |
| Connection pooling | Manage and reuse network connections |

One HTTP client can manage multiple simultaneous connections. A shared client does not mean requests run sequentially. Pool limits constrain active connections, while the event loop can continue scheduling other tasks.

## 9. Interview questions and answers

**What is FastAPI dependency injection?** Automatic resolution of declared dependencies, improving separation of concerns, reuse and testability.

**Does Depends create a singleton?** No. Object lifetime depends on the dependency implementation and resource lifecycle.

**If 100 requests use our dependency, how many times does it execute?** 100 times, assuming one resolution per request. The shared client is created once per worker lifespan.

**Does dependency caching persist across requests?** No. Default caching is within a request. Application-wide reuse comes from lifespan and app.state in our implementation.

**Why use Request in the dependency?** To access the current application and its shared state. Request is not the outgoing HTTP client.

**Why not create AsyncClient inside every dependency call?** That prevents cross-request connection reuse and requires separate cleanup for each client.

**Who closes our shared client?** The lifespan context manager, not the router, service or Depends itself.

**Can dependencies have dependencies?** Yes. FastAPI resolves nested dependency graphs automatically.

**How does Depends help testing?** Dependency overrides let tests replace real resources with controlled alternatives.

**Does Depends improve API speed?** Not inherently. Shared connection pooling provides the network efficiency; Depends improves architecture and testing.

## 10. Final recap

Calling a function 100 times does not necessarily create 100 objects. Retrieving an existing object is different from constructing a new one. Our architecture separates resource creation, retrieval, usage and cleanup.

Next lesson: concurrent batch generation using asyncio.gather().

These notes summarize the discussed implementation; they are not an independently verified copy of the local repository.
