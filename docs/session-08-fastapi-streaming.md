# Session 8 — FastAPI HTTP Streaming

## Core concepts
A coroutine returns one final result and is consumed with `await`. An asynchronous generator yields incremental values and is consumed with `async for`. Calling an async generator creates an object without running its body. `yield` supplies a value and suspends execution; `print` merely displays a value. `StreamingResponse` consumes the generator for us.

Streaming reduces time to first useful content, not necessarily total generation time. It does not guarantee that each yield corresponds to a separate network packet or client read.

## Service: app/services/llm_service.py
```python
import asyncio
from collections.abc import AsyncIterator

async def generate_stream_text(prompt: str, model: str) -> AsyncIterator[str]:
    text = f"Simulated response from {model}: {prompt}"
    for word in text.split():
        await asyncio.sleep(0.3)
        yield word + " "
```
This is simulated generation, not an actual LLM. `text.split()` includes the simulated response prefix; `prompt.split()` only echoes the input. Splitting also normalizes whitespace and allocates a list. A real provider supplies incremental chunks directly.

## Router: app/routers/generate.py
Add to the existing router (prefix `/generate`), preserving other endpoints.
```python
from fastapi.responses import StreamingResponse
from app.schemas.generate import GenerateRequest
from app.services.llm_service import generate_stream_text

@router.post("/stream", response_class=StreamingResponse)
async def generate_stream(request: GenerateRequest) -> StreamingResponse:
    response = generate_stream_text(request.prompt, request.model)
    return StreamingResponse(content=response, media_type="text/plain")
```
`response_class` is optional documentation metadata here. No Pydantic response model is needed for the streamed body. Request validation still applies. No `await` on the generator call, no `print`, no `asyncio.run` inside FastAPI.

## Execution flow
Client POST → Pydantic validates → router creates generator → returns StreamingResponse → response sends headers and iterates generator → service awaits and yields → ASGI server transmits chunks → client displays them.

## Local testing (PowerShell)
```powershell
python -m uvicorn app.main:app --reload
```
Create `request.json`:
```json
{"prompt":"Explain AI","model":"llama"}
```
```powershell
curl.exe -N -X POST "http://127.0.0.1:8000/generate/stream" -H "Content-Type: application/json" -d "@request.json"
```
Expected: `Simulated response from llama: Explain AI ` arrives progressively, ideally first word after 0.3s and six words after 1.8s. `-N` disables curl output buffering; proxies and other clients may still buffer. Swagger may display the whole body at once.

## Mistakes corrected
- Awaiting an async generator raises TypeError.
- Returning the generator directly is not the same as constructing StreamingResponse.
- `response_model="GenerateResponse"` is inappropriate for raw text streaming.
- Avoid naming a router function the same as its imported service.
- Batch endpoint must return generated `response`, not `request.prompts`.

## Interview Q&A
1. **Why async generators?** Incremental output with nonblocking waits between chunks.
2. **When does the generator execute?** When iteration requests its first value.
3. **Who consumes it?** StreamingResponse in this endpoint.
4. **What does media_type do?** Sets the response content type; it does not itself enable streaming.
5. **Does streaming reduce total compute?** Not inherently; it improves perceived latency.
6. **Are yield boundaries guaranteed on the client?** No, network and client buffering can combine or split chunks.
7. **Why no asyncio.run?** Uvicorn manages the event loop.
8. **Does async sleep block other requests?** No, it suspends the current task cooperatively.

## Status
Completed in Week 2. User reported words arriving one by one in curl. No independent execution of the local repository was performed.
