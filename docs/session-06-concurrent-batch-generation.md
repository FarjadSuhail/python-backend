# Session 6 — Concurrent Batch Generation

Week 2 | AI Backend Toolkit | Interview revision

## 1. Objective

Build `POST /generate/batch` to accept multiple prompts in one HTTP request and generate responses concurrently. This is useful for batch summarization, document processing, extraction and LLM evaluation. Our implementation uses simulated LLM responses, not a real provider.

## 2. Sequential versus concurrent execution

```python
# Sequential: each call finishes before the next starts
results = []
for prompt in prompts:
    results.append(await generate_text(prompt, model))

# Concurrent: schedule independent coroutines together
coroutines = [generate_text(prompt, model) for prompt in prompts]
results = await asyncio.gather(*coroutines)
```

For independent, non-blocking operations with no resource limits, sequential duration is approximately the sum of durations; concurrent duration is approximately the maximum duration.

| Prompts (2 seconds each) | Sequential | Concurrent |
|---|---:|---:|
| 3 | 6 s | 2 s |
| 5 | 10 s | 2 s |
| 10 | 20 s | 2 s |

Concurrency is not necessarily CPU parallelism. `await asyncio.sleep(2)` suspends a coroutine without blocking the event loop. Real providers may impose rate limits, connection limits and variable latency.

## 3. Coroutine objects and argument unpacking

Calling an async function creates a coroutine object; it does not immediately execute its body. `asyncio.gather()` schedules coroutine arguments and awaits their results.

```python
def add(a, b, c):
    return a + b + c

numbers = [10, 20, 30]
add(*numbers)  # equivalent to add(10, 20, 30): 60
# add(numbers) would raise TypeError
```

Likewise, `asyncio.gather(*tasks)` is equivalent to `asyncio.gather(tasks[0], tasks[1], ...)`. The star unpacks positional arguments; gather provides concurrency. Our variable `tasks` initially contains coroutine objects, not actual `asyncio.Task` instances.

## 4. Architecture

```text
POST /generate/batch
    -> BatchGenerateRequest (validation)
    -> generate_batch (router)
    -> generate_batch_text (service)
    -> asyncio.gather -> generate_text for each prompt
    -> BatchGenerateResponse (serialization)
```

Keep concurrency in the service layer, request handling in the router and data contracts in schemas. Preserve the existing single-generation endpoint.

## 5. Implementation

### app/schemas/generate.py

Add these classes alongside existing schemas:

```python
from typing import Literal
from pydantic import BaseModel, Field

class BatchGenerateRequest(BaseModel):
    prompts: list[str] = Field(min_length=1, max_length=10)
    model: Literal["gpt", "opus", "llama"] = "llama"

class BatchGenerateResponse(BaseModel):
    model: str
    total_prompts: int
    responses: list[str]
```

The list constraints validate the number of items, not the length of each string. `[""]` is accepted by this schema. Individual prompt validation was deferred. Ten prompts is a project design choice, not a universal provider limit.

### app/services/llm_service.py

```python
import asyncio

async def generate_text(prompt: str, model: str) -> str:
    await asyncio.sleep(2)
    return f"Simulated response from {model}: {prompt}"

async def generate_batch_text(
    prompts: list[str], model: str
) -> list[str]:
    tasks = [generate_text(prompt, model) for prompt in prompts]
    results = await asyncio.gather(*tasks)
    return results
```

### app/routers/generate.py

Add the imports and endpoint to the existing router (which already has prefix `/generate`).

```python
from app.schemas.generate import BatchGenerateRequest, BatchGenerateResponse
from app.services.llm_service import generate_batch_text

@router.post("/batch", response_model=BatchGenerateResponse)
async def generate_batch(request: BatchGenerateRequest) -> BatchGenerateResponse:
    response = await generate_batch_text(request.prompts, request.model)
    return BatchGenerateResponse(
        model=request.model,
        total_prompts=len(request.prompts),
        responses=response,
    )
```

## 6. Testing in Swagger

Run `python -m uvicorn app.main:app --reload` and open `http://127.0.0.1:8000/docs`.

Request to `POST /generate/batch`:

```json
{"prompts": ["What is RAG?", "What is an LLM?", "What is an AI agent?"], "model": "llama"}
```

Expected response:

```json
{
  "model": "llama",
  "total_prompts": 3,
  "responses": [
    "Simulated response from llama: What is RAG?",
    "Simulated response from llama: What is an LLM?",
    "Simulated response from llama: What is an AI agent?"
  ]
}
```

| Test | Expected |
|---|---|
| 3 or 10 prompts | 200, approximately 2 seconds |
| Empty list or 11 prompts | 422 |
| Missing model | Defaults to llama |
| Unsupported model | 422 |

## 7. Common mistakes from our implementation

| Mistake | Fix |
|---|---|
| Missing list constraints | `Field(min_length=1, max_length=10)` |
| Missing model default | `= "llama"` |
| Missing service return | `return results`; otherwise Python returns None despite annotation |
| `@rouer.post` | `@router.post` |
| Duplicate endpoint function name | Use `generate_batch` |
| Return annotation is request schema | Use `BatchGenerateResponse` |
| `request.prompt` | `request.prompts` |
| `count(request.prompts)` | `len(request.prompts)` |
| Missing response field | `responses=response` |

`len(["Hello", "World", "Hello"])` is 3; `.count("Hello")` is 2. Type annotations do not enforce return types at runtime; mypy can flag a missing return.

## 8. Completion order versus result order

`gather()` preserves input order, regardless of completion order.

| Prompt | Duration | Completion rank | Result position |
|---|---:|---:|---:|
| 1 | 2 s | 2 | 1 |
| 2 | 4 s | 4 | 2 |
| 3 | 6 s | 5 | 3 |
| 4 | 1 s | 1 | 4 |
| 5 | 3 s | 3 | 5 |

Sequential: 16 seconds. Concurrent: approximately 6 seconds. Prompt 4 finishes first, but prompt 1 appears first in the returned list. Gather waits for all successful results before returning; it does not stream each result as it finishes.

## 9. Failure handling

By default, gather propagates the first raised exception to its caller. Other submitted awaitables are not automatically cancelled merely because one fails. Without handling, our endpoint typically returns HTTP 500.

```python
results = await asyncio.gather(*tasks, return_exceptions=True)
```

This collects exceptions alongside successful values. Our current `list[str]` response contract cannot represent exceptions directly; a partial-success response schema and explicit error handling would be needed. We deferred this implementation to the error-handling session.

## 10. Interview questions and answers

**Why use gather instead of await inside a loop?** Independent I/O-bound coroutines can overlap their waiting time instead of executing one after another.

**What does `*tasks` do?** Unpacks an iterable into positional arguments. It does not schedule anything itself.

**Does gather return in completion order?** No, it preserves input order.

**Ten independent two-second calls: how long?** Approximately 20 seconds sequentially or 2 seconds concurrently, assuming no limits or blocking operations.

**What if one call fails?** By default the exception propagates; siblings are not automatically cancelled. `return_exceptions=True` collects failures as values.

**Where should batch concurrency live?** In the service layer so the router remains thin and the logic is reusable.

**Does async mean parallel CPU execution?** No. Async concurrency lets operations overlap, particularly while waiting for I/O.

## 11. Revision checklist

- [ ] Explain coroutine objects versus function references.
- [ ] Explain unpacking independently of asyncio.
- [ ] Implement a batch schema, service and router from scratch.
- [ ] Calculate sequential and ideal concurrent durations.
- [ ] Explain input order versus completion order.
- [ ] Explain default gather failure behavior and partial-success tradeoffs.

Session 6 practical implementation was reported working by the learner; these notes reconstruct the discussed code, not an independently inspected repository.

Next: Session 7 — Generators and `yield`, followed by asynchronous generators and FastAPI streaming.
