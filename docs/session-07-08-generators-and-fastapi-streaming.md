# Sessions 7–8: Python Generators and FastAPI Streaming

Week 2 | AI Backend Engineering | Interview revision and practical reference

## Session 7 — Generators and yield

### 1. Return versus yield

A normal function returns a result and finishes. A generator produces values incrementally, suspending at each `yield` and preserving its local state until resumed.

```python
def generate_words(sentence: str):
    yield from sentence.split()
```

Calling `generate_words("Hello World")` creates a generator object. Its body does not execute until iteration begins.

```python
gen = generate_words("Hello World")
print(next(gen))  # Hello
print(next(gen))  # World
# Another next(gen) raises StopIteration.
```

A `for` loop automatically requests values and handles exhaustion.

```python
for word in generate_words("Hello World"):
    print(word)
```

- `yield` produces a value.
- `for` or `next()` consumes it.
- `print()` displays it; it is not required for generation.

A loop containing only `pass` still consumes the generator but displays nothing. A generator is normally single-use once exhausted.

### 2. yield from

```python
from collections.abc import Iterator

def generate_words(sentence: str) -> Iterator[str]:
    yield from sentence.split()
```

This delegates iteration to the list returned by `split()`. It is equivalent here to looping over the list and yielding each word. In contrast, `yield sentence.split()` yields the entire list once.

Generators can reduce memory usage by avoiding accumulation of all output values, but this example still allocates the complete list through `split()`.

### 3. Asynchronous generators

File: `generator_practice.py`

```python
import asyncio
from collections.abc import AsyncIterator

async def generate_words(sentence: str) -> AsyncIterator[str]:
    for word in sentence.split():
        await asyncio.sleep(0.5)
        yield word

async def main():
    async for word in generate_words("AI engineering is interesting"):
        print(word)

if __name__ == "__main__":
    asyncio.run(main())
```

Expected output: AI at approximately 0.5s, engineering at 1s, is at 1.5s, interesting at 2s.

The inner loop uses regular `for` because `split()` returns a synchronous list. The outer loop uses `async for` because obtaining the next value may require asynchronous waiting.

The delay belongs inside the generator to simulate slow production, not slow display. `await asyncio.sleep()` allows the event loop to run other work while waiting. `yield` delivers a value and suspends the generator until the next value is requested.

### 4. Coroutine versus asynchronous generator

```python
async def function_a():
    return "Hello"

async def function_b():
    yield "Hello"
```

Inside an async function:

```python
result = await function_a()
async for result in function_b():
    print(result)
```

| Feature | Coroutine | Async generator |
|---|---|---|
| Definition | async def without yield | async def with yield |
| Result | One final result | Zero or more incremental values |
| Consumption | await | async for / anext() |
| AI use case | Complete response | Streaming response |

An async generator cannot be directly awaited. `await function_b()` raises TypeError. Calling it creates an async generator object without executing its body. `yield from` is not supported in async generators.

### 5. Mistakes corrected in practice

| Mistake | Correction |
|---|---|
| Parameter named `sen`, body uses `sentence` | Use consistent names |
| `yield from` in async def | Explicit loop with yield |
| Regular for consuming async generator | async for |
| await at top level in a normal script | async main and asyncio.run(main()) |
| Delay in consumer | Delay in producer for this simulation |

## Session 8 — FastAPI StreamingResponse

### 1. Why streaming?

A normal response waits for the complete result before sending the body. Streaming sends incremental content as it becomes available, reducing time to first useful content. It does not necessarily reduce total generation time.

Existing project endpoints:

| Endpoint | Behaviour |
|---|---|
| POST /generate | Complete JSON response |
| POST /generate/batch | Concurrent generation, complete JSON response |
| POST /generate/stream | Incremental plain-text response |

### 2. Service implementation

File: `app/services/llm_service.py`

Add this function alongside existing generation functions:

```python
import asyncio
from collections.abc import AsyncIterator

async def generate_stream_text(
    prompt: str, model: str
) -> AsyncIterator[str]:
    text = f"Simulated response from {model}: {prompt}"
    for word in text.split():
        await asyncio.sleep(0.3)
        yield word + " "
```

For prompt `Explain AI` and model `llama`, the constructed string is `Simulated response from llama: Explain AI`. Six words are yielded, approximately 0.3 seconds apart, for about 1.8 seconds total.

`prompt.split()` would stream only the original input. `text.split()` streams the simulated response, including the model name. Both can demonstrate streaming, but the latter matches our exercise. Adding spaces after words keeps output readable (with a trailing space). Splitting also normalizes whitespace; this is a simulation, not real tokenization.

A real LLM streaming API provides incremental chunks; we will not need artificial sleeps or manual splitting.

### 3. Router implementation

File: `app/routers/generate.py`

Reuse the existing router with prefix `/generate` and existing `GenerateRequest` schema. Add these imports and endpoint, retaining the existing routes:

```python
from fastapi.responses import StreamingResponse
from app.schemas.generate import GenerateRequest
from app.services.llm_service import generate_stream_text

@router.post("/stream")
async def generate_stream(request: GenerateRequest) -> StreamingResponse:
    response = generate_stream_text(request.prompt, request.model)
    return StreamingResponse(
        content=response,
        media_type="text/plain"
    )
```

No `await` on the generator call, no explicit consuming loop, no `print()`, and no `asyncio.run()` inside FastAPI. Uvicorn manages the event loop. The streaming route does not use a Pydantic response model for its plain-text body; request validation still applies.

### 4. Execution flow

1. Client sends POST /generate/stream with JSON.
2. FastAPI validates the request using GenerateRequest.
3. Router calls generate_stream_text, creating an async generator object. No service body has executed yet.
4. Router returns StreamingResponse containing that generator.
5. The response starts asynchronous iteration. The service constructs text, waits 0.3s and yields the first word.
6. StreamingResponse and the ASGI server send the chunk to the client.
7. Iteration resumes until the generator is exhausted and the response ends.

Conceptually, StreamingResponse consumes the generator like this (pseudocode):

```python
async for chunk in response:
    # Send chunk to the HTTP client
    pass
```

The router returns before generation finishes, but the HTTP response remains active until streaming finishes. Network intermediaries and clients can buffer or combine chunks, so one yield is not guaranteed to equal one network read.

### 5. Media types

`media_type` sets the response Content-Type (a charset may also be added for text).

| Media type | Purpose |
|---|---|
| text/plain | Plain text |
| application/json | JSON |
| text/html | HTML |
| text/event-stream | Server-Sent Events (next session) |

Setting the media type alone does not implement streaming; StreamingResponse and its iterable provide that behaviour.

### 6. Mistakes corrected in our router

- `response_model="GenerateResponse"`: remove for the plain-text streaming route.
- `await generate_stream_text(...)`: invalid because the service returns an async generator, not a coroutine.
- Returning the generator directly: wrap it in StreamingResponse.
- Naming the endpoint the same as the imported service: use `generate_stream` for the endpoint and `generate_stream_text` for the service to avoid shadowing.
- Batch endpoint unrelated bug: `responses=request.prompts` discards generated results. Use `responses=response`, where `response` is the awaited batch service result.

### 7. Test on Windows PowerShell

Start the server from the project root:

```powershell
python -m uvicorn app.main:app --reload
```

Create `request.json` in the project root:

```json
{
    "prompt": "Artificial intelligence is transforming the way we work",
    "model": "llama"
}
```

In another terminal:

```powershell
curl.exe -N -X POST "http://127.0.0.1:8000/generate/stream" -H "Content-Type: application/json" -d "@request.json"
```

`-N` disables curl output buffering; `-X POST` specifies the method; `-H` sets the request header; `-d` sends the JSON file as the body. Expected: words appear progressively, first after roughly 0.3 seconds and all 12 words after roughly 3.6 seconds, excluding overhead.

Swagger UI may buffer the body, so it is not a reliable visual test of incremental delivery.

**Observed result:** You reported that words appeared one by one in your local curl test. No independent execution or automated test was performed here.

## Interview revision — questions and answers

1. **What is a generator?** An iterator-producing function that yields values incrementally and preserves execution state between yields.
2. **Does calling a generator execute its body?** No. Iteration starts execution.
3. **What is the difference between yield and print?** Yield provides a value to the consumer; print displays a value.
4. **Does a loop with pass consume a generator?** Yes, without displaying the values.
5. **Why async for?** It obtains values from an asynchronous iterable, allowing asynchronous waiting for each next value.
6. **Can you await an async generator directly?** No, it raises TypeError. Use async for or await anext(generator) for an individual value.
7. **Why regular for inside our async generator?** The input to that loop is a synchronous list.
8. **Does await asyncio.sleep block the entire server?** No, it suspends the current execution while the event loop can run other work.
9. **Does async automatically make generation concurrent?** No. Our generator produces words sequentially; other requests can progress during asynchronous waits.
10. **Why use StreamingResponse?** It consumes an iterable or async iterable and sends its output incrementally as an HTTP response.
11. **Why no await on the streaming service call?** The call creates an async generator; StreamingResponse consumes it later.
12. **Why no response_model for this endpoint?** Its response is streamed plain text rather than a complete Pydantic JSON object.
13. **Does streaming reduce total latency?** Not necessarily; its main benefit is earlier delivery of useful content.
14. **Why use curl -N?** To disable curl output buffering when observing streaming.
15. **Is each yield guaranteed to arrive as a separate network chunk?** No. Transport and client buffering may split or combine data.
16. **What is the difference between batch and streaming generation?** Batch runs multiple generation operations concurrently and returns collected results; streaming progressively delivers output from a generation operation.

## Completion checklist

- [x] Understand return, yield, next and iteration.
- [x] Distinguish coroutine and async generator consumption.
- [x] Implement simulated streaming service and FastAPI route.
- [x] Observe incremental output using curl locally (user-reported).
- [ ] Next session: SSE event formatting and structured streaming.

Scope: revision of our Sessions 7 and 8, with small technical clarifications for interviews. SSE implementation, real LLM integration, cancellation, and production error handling are deferred.
