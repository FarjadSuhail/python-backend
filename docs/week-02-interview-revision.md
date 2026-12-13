# Week 2 — Python, Async APIs & FastAPI

Interview revision guide | AI Backend Toolkit | Checkpoint before FastAPI `Depends()`

Scope: our adapted Week 2 lessons, including practical exercises and corrections. Protocol was introduced but not assessed; framework-managed dependency injection, streaming, SSE and formal testing are upcoming. Examples are illustrative, not a tested snapshot of the local repository.

## Contents

1. Python typing and interfaces
2. Async Python and concurrency
3. HTTP and HTTPX
4. FastAPI fundamentals
5. Pydantic and response validation
6. Backend architecture and routing
7. External API integration
8. Manual dependency injection, lifespan and connection pooling
9. Interview questions and common mistakes
10. Practical revision checklist

## 1. Python typing and interfaces

### Duck typing, ABCs and Protocol

Duck typing means an object can be used if it supports the required operation, regardless of its inheritance. A compatible method needs an appropriate signature, not just the right name.

```python
def ask_model(provider, prompt):
    return provider.generate(prompt)
```

An abstract base class (ABC) declares a nominal interface. A subclass that does not implement an abstract method cannot be instantiated.

```python
from abc import ABC, abstractmethod

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> str:
        ...

class LocalProvider(LLMProvider):
    def generate(self, prompt: str) -> str:
        return f"Local: {prompt}"
```

An ABC checks that abstract methods have been overridden, not that their signatures are compatible. A subclass implementing `generate(self)` can be instantiated but calling it with a prompt raises `TypeError`. Static checking can catch incompatible overrides.

A compatible unrelated class may work at runtime but mypy rejects it when the parameter is annotated with the ABC. A `Protocol` provides structural typing: compatible methods are sufficient without explicit inheritance.

```python
from typing import Protocol

class Provider(Protocol):
    def generate(self, prompt: str) -> str: ...

def ask_model(provider: Provider, prompt: str) -> str:
    return provider.generate(prompt)
```

Protocol was introduced briefly; deeper practice was deferred.

### Type annotations vs runtime behavior

Annotations communicate expected types; Python does not automatically enforce or convert them. Mypy checks types statically. `Any` weakens those checks.

```python
def get_token_count() -> int:
    raw_tokens = "1000"
    return int(raw_tokens)
```

Returning `raw_tokens` directly would return a string despite the annotation. `int("unknown")` raises `ValueError` even though mypy accepts the conversion. Static typing does not guarantee valid runtime values.

```python
def calculate_cost(tokens: int, price_per_token: float) -> float:
    return tokens * price_per_token
```

| Arguments | Runtime | Mypy |
|---|---|---|
| `100, 0.01` | works | accepts |
| `"100", 0.01` | TypeError | rejects |
| `100, 2` | works, result is int | accepts (int allowed where float expected) |
| `100.5, 0.01` | works | rejects |

Install/run: `python -m pip install mypy`, `python -m mypy app`.

## 2. Async Python and concurrency

- `async def` defines a coroutine function. Calling it creates a coroutine object; it does not immediately execute the body.
- `await` waits for an awaitable. During non-blocking I/O the current coroutine suspends and the event loop can run other tasks.
- `time.sleep()` blocks the calling thread; `await asyncio.sleep()` suspends the coroutine.
- `asyncio.run()` starts an event loop for a standalone script. Do not call it inside an already-running FastAPI event loop.
- Async is useful for I/O-bound work; it does not automatically parallelize CPU-heavy work.

```python
import asyncio

async def fetch_customer():
    await asyncio.sleep(2)
    return 1

async def fetch_documents():
    await asyncio.sleep(3)
    return ["document"]

async def fetch_account():
    await asyncio.sleep(4)
    return {"active": True}

async def main():
    customer, documents, account = await asyncio.gather(
        fetch_customer(), fetch_documents(), fetch_account()
    )
    print(customer, documents, account)

asyncio.run(main())
```

Sequential awaits take approximately 2+3+4 = 9 seconds. Concurrent gather takes approximately max(2,3,4) = 4 seconds under ideal conditions. Gather returns results in input order, not completion order. Pass coroutine objects (`fetch_customer()`), not function references (`fetch_customer`).

If documents depend on the customer ID, fetch the customer first, then documents. Start independent account work using `asyncio.create_task()` and await it later. The critical path is max(2+3,4) = 5 seconds in the successful example. Production task failure and cancellation handling are later topics.

Separate incoming FastAPI requests already run concurrently when their handlers await non-blocking I/O; gather is useful for multiple independent operations within one request.

## 3. HTTP and HTTPX

HTTP requests have a method, URL, headers and optionally a body. Responses contain a status, headers and optionally a body. GET retrieves data; POST submits data; DELETE requests deletion. JSON is a wire format, not a Python dictionary until parsed.

| Status | Meaning |
|---|---|
| 200 | Success |
| 201 | Created |
| 400 | Bad request |
| 401 | Authentication required/failed |
| 403 | Forbidden |
| 404 | Not found |
| 422 | Request validation failed (typical FastAPI behavior) |
| 429 | Too many requests |
| 500 | Internal server error |
| 503 | Service unavailable |

```python
import asyncio
import httpx

BASE_URL = "https://jsonplaceholder.typicode.com"

async def fetch_user(client):
    response = await client.get(f"{BASE_URL}/users/1")
    response.raise_for_status()
    return response.json()

async def fetch_posts(client):
    response = await client.get(f"{BASE_URL}/posts", params={"userId": 1})
    response.raise_for_status()
    return response.json()

async def main():
    async with httpx.AsyncClient(timeout=10.0) as client:
        user, posts = await asyncio.gather(fetch_user(client), fetch_posts(client))
        print(user["name"], len(posts))

asyncio.run(main())
```

`response.raise_for_status()` checks status and raises on non-2xx responses; on success it returns the HTTPX Response, not parsed data. `response.json()` parses the body. A JSON object becomes a dict; an array becomes a list. Use `user["name"]`, not `user.name` or `user[0].name` for a dictionary response. Use `params` for query parameters. A shared client avoids redundant creation and allows connection reuse.

## 4. FastAPI fundamentals

Setup in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install fastapi "uvicorn[standard]" httpx
python -m uvicorn app.main:app --reload
```

For the earlier single-file project use `main:app` instead. `--reload` is for development. Swagger UI: `http://127.0.0.1:8000/docs`; OpenAPI schema: `/openapi.json`.

```python
from fastapi import FastAPI
app = FastAPI(title="AI Backend Toolkit", version="0.1.0")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/models/{model_id}")
async def get_model(model_id: str):
    return {"model_id": model_id}

@app.get("/search")
async def search(query: str, limit: int = 5):
    return {"query": query, "limit": limit}
```

- Path parameter: `/models/llama`; placeholder and function parameter names must match.
- Query parameter: `/search?query=hello&limit=3`; default values make parameters optional unless otherwise specified.
- Body: typically a Pydantic model for POST requests.
- FastAPI serializes returned dictionaries to JSON; no manual `json.dumps()` needed.
- Use distinct endpoint function names. Reusing names can rebind Python references even if decorators already registered the functions.
- Uvicorn manages the server/event loop; async handlers can await I/O directly.

## 5. Pydantic: request and response models

```python
from typing import Literal
from pydantic import BaseModel, Field

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=5000)
    model: Literal["gpt", "llama", "opus"] = "llama"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=500, ge=1, le=4096)

class GenerateResponse(BaseModel):
    prompt: str
    model: str
    response: str
```

These limits are our application choices, not universal model-provider limits. Pydantic validates and may coerce compatible values by default. Type validation alone would allow temperature 100; constraints enforce allowed ranges. Missing required fields or invalid request values typically yield 422.

```python
@app.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    return {"prompt": request.prompt, "model": request.model,
            "response": "Simulated", "internal_api_key": "dummy"}
```

The declared response model validates, serializes and filters returned data: the extra dummy key is excluded. A missing required response field is a server-side error (normally 500). Never rely on filtering as the only protection for secrets. A return annotation is not itself Python runtime validation; FastAPI can use it to infer a response model when one is not explicitly provided.

## 6. Backend architecture and routing

```text
app/
  __init__.py
  main.py
  routers/
    __init__.py
    generate.py
    users.py
    products.py
  schemas/
    __init__.py
    generate.py
    users.py
    products.py
  services/
    __init__.py
    llm_service.py
    user_service.py
    product_service.py
```

| Layer | Responsibility |
|---|---|
| main.py | Assemble app, register routers, manage shared resources |
| routers | HTTP endpoint/controller, coordinate services and response |
| schemas | Request/response data contracts |
| services | Business logic and external API operations |

FastAPI's decorated endpoint function often acts as the controller in Express terminology. Keep it thin; services can remain independent of FastAPI. Business-level batch concurrency generally belongs in the service. Separate controllers are possible but not necessary for our small project.

```python
# routers/generate.py
from fastapi import APIRouter
from app.schemas.generate import GenerateRequest, GenerateResponse
from app.services.llm_service import generate_text

router = APIRouter(prefix="/generate", tags=["Generation"])

@router.post("", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    response = await generate_text(request.prompt, request.model)
    return GenerateResponse(prompt=request.prompt, model=request.model, response=response)
```

```python
# services/llm_service.py
import asyncio

async def generate_text(prompt: str, model: str) -> str:
    await asyncio.sleep(2)
    return f"Simulated response from {model}: {prompt}"
```

`APIRouter()` creates a router instance. `prefix` changes URLs; `tags` groups endpoints in Swagger/OpenAPI, not routing. Multiple tags are allowed. Importing the router loads its module; `app.include_router(users_router)` registers all endpoints attached to that object. It does not execute endpoint functions or automatically discover every router in the file. Do not repeat the same prefix at registration if already defined. Remove duplicate old routes after refactoring.

## 7. External API integration

Our examples: JSONPlaceholder `/users/{user_id}` and DummyJSON `/products/{product_id}`. These are public demo APIs; live data may change.

```python
# schemas/users.py
from pydantic import BaseModel

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
```

```python
# schemas/products.py
from pydantic import BaseModel

class ProductResponse(BaseModel):
    id: int
    title: str
    price: float
    category: str
    rating: float
    stock: int
```

The original product exercise requested six fields; the later lifespan example used your two-field schema. Either works if the response mapping matches. Returning the raw dictionary with a response model avoids manual mapping when keys match.

Common errors from our exercises:

- `"/BASE_URL/{user_id}"` is not interpolation; use `f"{BASE_URL}/users/{user_id}"`.
- `response.user_id` is not valid for a dict; use `response["id"]`.
- Products have `title`, not `name`.
- `@router.get("/{product_id}")` with `prod_id: int` creates a mismatch; FastAPI interprets `prod_id` as a query parameter. `%7Bproduct_id%7D` in the URL means literal encoded braces.
- Importing `fetch_product` and defining an endpoint with the same name shadows the import. Calling `fetch_product()` inside it then recurses. Name the endpoint `get_product`.
- Define fixed paths like `/compare` before dynamic `/{product_id}` when they could overlap.

Test valid IDs (200), non-integer IDs (422), and missing upstream IDs. In our current implementation, unhandled upstream HTTP errors generally become local 500 responses, not automatically 404. Proper error translation is deferred.

### 8.8 Manual dependency injection, lifespan and connection pooling

AI Backend Toolkit | FastAPI + HTTPX | Revision notes before `Depends()`

### 8.1 Why the original implementation needed improvement

Creating `httpx.AsyncClient()` inside a service for every incoming request creates and closes a separate client each time. This prevents effective connection reuse across incoming requests and adds network setup overhead (TCP, TLS and potentially DNS).

Moving client creation into the router alone does not solve this problem: 100 requests still create 100 clients, assuming one service call per request.

### 8.2 Manual dependency injection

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

### 8.3 Application lifespan and shared client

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

### 8.4 Accessing the shared client from routers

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

### 8.5 HTTP clients, connections and connection pooling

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

### 8.6 Async execution versus sequential execution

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

### 8.7 Worked example: 50 requests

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

### 8.8 Key mental model

| Concept | Responsibility |
|---|---|
| Dependency injection | Supplies resources from outside a function |
| AsyncClient | Manages outgoing HTTP requests and connections |
| Connection pool | Limits and reuses network connections |
| async/await | Enables non-blocking waiting for I/O |
| Lifespan | Manages application resource creation and cleanup |
| app.state | Stores application-level resources |
| Request | Gives access to the incoming request and application |

### 8.9 Practical verification

- [ ] Both services accept a typed `httpx.AsyncClient` parameter.
- [ ] Neither service nor router creates a client per request.
- [ ] Lifespan creates and closes the shared client.
- [ ] Both routers retrieve the client from application state.
- [ ] GET `/products/1` and GET `/users/1` return expected responses.
- [ ] Existing router registrations and response schemas remain intact.

### 8.10 Next: FastAPI Depends()

Currently each router manually retrieves `request.app.state.http_client`. Next we will centralize this lookup in a dependency provider and use `Depends()` to let FastAPI supply the client automatically. The lifespan and service-layer design will remain in place.

Scope: these notes summarize Session 5 up to manual dependency injection and connection pooling, not the entire learning roadmap. Code snippets are reference examples, not a verified copy of the local repository. Error handling, testing and `Depends()` implementation are deferred.

## 9. Rapid interview Q&A — entire week

**Does async mean parallel?** No. Async allows cooperative concurrency while waiting; CPU parallelism is a separate concern.

**Why use gather?** To schedule independent awaitables concurrently and collect results in input order.

**Does await block the entire server?** No, an await on non-blocking I/O suspends the current coroutine, not the event loop.

**ABC vs Protocol?** ABC is nominal inheritance-based typing; Protocol supports structural typing. Neither automatically validates all runtime behavior.

**Why Pydantic if Python already has annotations?** Pydantic performs runtime parsing and validation of data; annotations alone do not.

**What is a 422 vs 500?** Invalid request data typically produces 422; an unhandled server exception or invalid response model normally produces 500.

**Why separate routers and services?** Keep HTTP concerns separate from reusable business logic, making code easier to maintain and test.

**What does include_router do?** Registers endpoints attached to a router object with the main application.

**What are tags?** OpenAPI documentation grouping, not URL routing.

**What is dependency injection?** Supply a dependency externally rather than creating it within the consumer. It does not require a framework.

**Why not create the client in each router?** It improves service independence but still creates a client per request, preventing cross-request connection reuse.

**Why lifespan?** Create shared resources at startup and release them at shutdown; one client per application lifespan/worker in our design.

**Request vs AsyncClient?** Request represents incoming HTTP context; AsyncClient sends outgoing HTTP requests. Retrieve the latter using `request.app.state.http_client`.

**Can one client handle multiple simultaneous requests?** Yes, its pool manages multiple connections. Under HTTP/1.1, ten connections can handle up to ten active outgoing requests in our simplified scenario.

**50 requests, 10 connections, 2 seconds each?** Ideally 10 seconds, not 100. Waiting requests acquire available connections as they free up. With 100 requests, 20 connections, 3 seconds each: ideally 15 seconds. Real latency, pool timeouts, upstream limits and connection setup may change results.

**What is max_keepalive_connections?** Maximum idle connections retained for reuse, not the maximum number of active requests.

**Does a 10-second HTTPX timeout mean a 10-second total request deadline?** No; HTTPX timeout settings apply to network phases such as connect, read, write and pool acquisition.

## 10. Practical revision checklist

- [ ] Explain duck typing, ABCs, annotations and runtime conversion.
- [ ] Predict sequential vs concurrent timings and explain coroutine objects.
- [ ] Implement HTTPX calls with correct URL, status checking and JSON parsing.
- [ ] Build path/query/body endpoints and inspect Swagger.
- [ ] Validate request values and filter response fields using Pydantic.
- [ ] Explain router registration, prefixes, tags and service separation.
- [ ] Rebuild users/products integrations without copying.
- [ ] Explain manual DI, lifespan, app state and shared client cleanup.
- [ ] Calculate ideal connection-pool throughput and explain its assumptions.

### Git workflow used in practice

```powershell
git status
git add .
git commit -m "feat: integrate external user and product APIs using async HTTPX"
git remote -v
git branch --show-current
# Only if origin is not configured:
git remote add origin https://github.com/FarjadSuhail/python-backend.git
# If current branch is master:
git push -u origin master
```

Use the actual current branch and repository. Subsequent pushes can use `git push` after upstream setup. Do not commit `.venv` or secrets. Inspect staged changes before committing.

### Next checkpoint

FastAPI `Depends()` will centralize retrieval of the existing shared client. The lifespan and service functions can remain unchanged. After that: concurrent batch generation, generators and yield, StreamingResponse, SSE, error handling and testing. These are upcoming topics, not completed material.
