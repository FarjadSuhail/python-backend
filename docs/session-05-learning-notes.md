# Session 5 — Dependency Injection and Connection Pooling

AI Backend Toolkit | FastAPI + HTTPX | Revision notes before `Depends()`

## 1. Why the original implementation needed improvement

Creating `httpx.AsyncClient()` inside a service for every incoming request creates and closes a separate client each time. This prevents effective connection reuse across incoming requests and adds network setup overhead (TCP, TLS and potentially DNS).

Moving client creation into the router alone does not solve this problem: 100 requests still create 100 clients, assuming one service call per request.

## 2. Manual dependency injection

A dependency is a resource a function needs to perform its work. Dependency injection means supplying that resource from outside rather than creating it inside the function. No framework is required.

```python
import httpx

BASE_URL = "https://dummyjson.com"

async def fetch_product(
    product_id: int, client: httpx.AsyncClient
) -> dict:
    response = await client.get(f"{BASE_URL}/products/{product_id}")
    response.raise_for_status()
    return response.json()
```

Benefits: separation of concerns, easier testing and substitution of dependencies, and the ability to reuse resources. DI itself does not guarantee connection reuse; the supplied client must actually be shared.

`raise_for_status()` checks HTTP status and returns the HTTPX response on success; `response.json()` parses its JSON body. A JSON object becomes a Python dictionary. Type annotations do not enforce types at runtime.

## 3. Application lifespan and shared client

In `app/main.py` (keep existing router imports and registrations):

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
import httpx

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=10.0) as client:
        app.state.http_client = client
        yield

app = FastAPI(
    title="AI Backend Toolkit",
    version="0.1.0",
    lifespan=lifespan,
)
```

- Before `yield`: startup creates and stores the client.
- At `yield`: the lifespan context remains open while the application serves requests.
- After `yield`: shutdown exits the context manager and closes the client and its connections.
- `async with` handles cleanup on context exit, including exceptions. No separate `aclose()` is needed here.
- Normally there is one client per application worker/lifespan, not one across all worker processes.

The component owning a resource's lifecycle should also manage its cleanup.

## 4. Accessing the shared client from routers

In `app/routers/products.py`:

```python
from fastapi import APIRouter, Request
from app.schemas.products import ProductResponse
from app.services.product_service import fetch_product

router = APIRouter(prefix="/products", tags=["Products"])

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, request: Request) -> dict:
    client = request.app.state.http_client
    return await fetch_product(product_id, client)
```

`Request` represents the incoming HTTP request; `httpx.AsyncClient` sends outgoing HTTP requests. They are different objects. FastAPI supplies `Request` automatically. `request.app.state.http_client` retrieves the existing client, not a new one.

The users router follows the same pattern, passing `user_id` and the shared client to `fetch_user`. The user service uses `https://jsonplaceholder.typicode.com/users/{user_id}`. Returning the dictionary directly allows FastAPI's response model to validate and filter it to the declared fields.

Architecture:

```text
main.py (lifespan owns shared client)
    |
    +-- app.state.http_client
           |-- users router --> user service --> JSONPlaceholder
           |-- products router --> product service --> DummyJSON
```

## 5. HTTP clients, connections and connection pooling

An HTTP client manages outgoing requests and a connection pool. A pool maintains multiple network connections and can reuse compatible idle connections for subsequent requests. A shared client can communicate with different hosts, but connections are not interchangeable between unrelated destinations.

```python
limits = httpx.Limits(
    max_connections=10,
    max_keepalive_connections=5,
)
# Pass limits=limits to AsyncClient in lifespan if needed.
```

- `max_connections`: maximum number of connections in the pool.
- `max_keepalive_connections`: maximum number of idle connections retained for reuse; not a limit on active requests.
- `timeout=10.0`: configures HTTPX operation timeouts, including waiting for a pooled connection; not a strict total request deadline.
- HTTPX standard default limits are 100 maximum connections and 20 idle keep-alive connections.

## 6. Async execution versus sequential execution

Within one coroutine, consecutive awaits are sequential:

```python
product1 = await fetch_product(1, client)
product2 = await fetch_product(2, client)
```

For independent operations within one coroutine, use `asyncio.gather()` when concurrency is appropriate:

```python
import asyncio

product1, product2 = await asyncio.gather(
    fetch_product(1, client),
    fetch_product(2, client),
)
```

Separate incoming FastAPI requests can already execute concurrently without explicitly using `gather()`. Awaiting network I/O suspends the current coroutine, not the whole event loop. A shared client does not force requests to execute sequentially.

## 7. Worked example: 50 requests

Assume one worker, HTTP/1.1, 10 available connections, 50 simultaneous incoming requests, one outgoing call per request, and exactly 2 seconds per outgoing call.

| Time | Requests completing |
|---|---|
| 0–2 s | 1–10 |
| 2–4 s | 11–20 |
| 4–6 s | 21–30 |
| 6–8 s | 31–40 |
| 8–10 s | 41–50 |

- Client instances: 1.
- Initially active outgoing requests: 10.
- Initially waiting for connections: 40.
- Sequential execution: 50 × 2 = 100 seconds.
- Ideal concurrent execution: ceil(50 / 10) × 2 = 10 seconds.

The pool does not wait for an entire batch to finish; each freed connection can serve another waiting request. This calculation assumes no timeouts, setup overhead, rate limits or other bottlenecks. HTTP/2 multiplexing can change the relationship between connections and concurrent requests.

## 8. Key mental model

| Concept | Responsibility |
|---|---|
| Dependency injection | Supplies resources from outside a function |
| AsyncClient | Manages outgoing HTTP requests and connections |
| Connection pool | Limits and reuses network connections |
| async/await | Enables non-blocking waiting for I/O |
| Lifespan | Manages application resource creation and cleanup |
| app.state | Stores application-level resources |
| Request | Gives access to the incoming request and application |

## 9. Practical verification

- [ ] Both services accept a typed `httpx.AsyncClient` parameter.
- [ ] Neither service nor router creates a client per request.
- [ ] Lifespan creates and closes the shared client.
- [ ] Both routers retrieve the client from application state.
- [ ] GET `/products/1` and GET `/users/1` return expected responses.
- [ ] Existing router registrations and response schemas remain intact.

## 10. Next: FastAPI Depends()

Currently each router manually retrieves `request.app.state.http_client`. Next we will centralize this lookup in a dependency provider and use `Depends()` to let FastAPI supply the client automatically. The lifespan and service-layer design will remain in place.

Scope: these notes summarize Session 5 up to manual dependency injection and connection pooling, not the entire learning roadmap. Code snippets are reference examples, not a verified copy of the local repository. Error handling, testing and `Depends()` implementation are deferred.
