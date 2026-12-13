# Session 9 — Server-Sent Events (SSE)

## Fundamentals
SSE is a UTF-8 event format delivered over HTTP streaming. It enables server-to-client events with named types and payloads. WebSockets support bidirectional messages over a persistent connection. SSE is a good fit for incremental AI text output; WebSockets may be useful for interactive bidirectional voice or gaming.

```text
event: token
data: {"content": "AI ", "index": 0}

```
`event:` names the event; `data:` carries text (optionally JSON). A blank line terminates an event: `\n\n` ends the data line and creates the blank line. Multiple data lines can form one event. The names start, token, done and error are our application convention, not required SSE event types. Optional SSE fields include `id` and `retry`; comment lines can be used as heartbeats.

Plain text uses `text/plain`; SSE uses `text/event-stream`. Both can use StreamingResponse. Our endpoint is POST and works with curl or a streaming fetch client with an SSE parser. Native browser EventSource uses GET and supports automatic reconnection; a POST fetch client must implement its own reconnection policy if needed.

## JSON payloads
`json.dumps(dict)` serializes Python objects to JSON strings. Interpolating a Python dictionary directly is not reliable JSON. `JSON.parse(event.data)` decodes JSON on a JavaScript client after SSE parsing. Create the token payload inside the loop; a dictionary does not automatically track changes in another variable. `enumerate(words)` provides zero-based indices. `len(words)` counts simulated chunks, not actual LLM tokens.

## Final teaching implementation
File: `app/services/llm_service.py`
```python
import asyncio
import json
from collections.abc import AsyncIterator

async def generate_sse_text(prompt: str, model: str) -> AsyncIterator[str]:
    text = f"Simulated response from {model}: {prompt}"
    words = text.split()
    start_payload = {"status": "started", "model": model}
    yield f"event: start\ndata: {json.dumps(start_payload)}\n\n"

    try:
        for index, word in enumerate(words):
            await asyncio.sleep(0.3)
            token_payload = {"content": word + " ", "index": index}
            yield f"event: token\ndata: {json.dumps(token_payload)}\n\n"
    except RuntimeError as error:
        # Teaching example only: avoid exposing internal errors in production.
        error_payload = {"message": str(error)}
        yield f"event: error\ndata: {json.dumps(error_payload)}\n\n"
        return
    except asyncio.CancelledError:
        print("Generation cancelled")
        raise

    done_payload = {"status": "completed", "total_chunks": len(words)}
    yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"
```
File: `app/routers/generate.py` (existing router prefix `/generate`)
```python
from fastapi.responses import StreamingResponse
from app.schemas.generate import GenerateRequest
from app.services.llm_service import generate_sse_text

@router.post("/sse", response_class=StreamingResponse)
async def generate_sse(request: GenerateRequest) -> StreamingResponse:
    response = generate_sse_text(request.prompt, request.model)
    return StreamingResponse(content=response, media_type="text/event-stream")
```
The optional response_class documents the response type; the actual media type is set on the returned object.

## Error handling and cancellation
Once HTTP headers have been sent, status 200 cannot become 500. If generation fails and the connection is still usable, send an application-level error event. Already received chunks remain available. A bare `return` after yielding the error terminates the async generator and prevents a misleading done event. `return value` is illegal in an async generator.

Cancellation can be delivered at an await point, such as asyncio.sleep. Catch CancelledError for logging or cleanup and re-raise to preserve cancellation. It inherits BaseException in modern Python, not Exception. Do not attempt to send an error to a disconnected client. A bare return or falling through can suppress cancellation. Use `finally` or async context managers for resource cleanup when integrating real providers. Disconnect behavior depends on ASGI/Starlette versions and timing; not every disconnect reaches this particular handler. Closing a local upstream stream does not guarantee the provider stops billing or computing immediately.

## Testing (PowerShell)
Use request.json with `{"prompt":"Explain AI","model":"llama"}`.
```powershell
curl.exe -N -X POST "http://127.0.0.1:8000/generate/sse" -H "Content-Type: application/json" -d "@request.json"
```
Expected start, six token events (indices 0–5), done with total_chunks 6. Example:
```text
event: start
data: {"status": "started", "model": "llama"}

event: token
data: {"content": "Simulated ", "index": 0}

```
Failure test: temporarily insert the following inside the loop before yielding the token:
```python
if index == 3:
    raise RuntimeError("Simulated LLM failure")
```
Expect start, three tokens, error, no done. Remove the intentional failure afterwards. Cancellation test: use a long prompt, press Ctrl+C while curl streams, check server logs and whether generation stops. The cancellation print is not guaranteed on every disconnect.

## Common mistakes corrected
- Static text inside f-string braces (invalid syntax).
- `request.prompy` instead of `request.prompt`.
- Referencing `word` before assignment (UnboundLocalError).
- Creating one payload outside the loop and expecting it to update.
- `except Runtime` instead of `except RuntimeError`.
- Yielding raw error text rather than a formatted SSE event.
- Incorrect indentation and unconditional return making done unreachable.
- Swallowing cancellation instead of re-raising.

## Interview Q&A
1. **Why SSE over raw text?** Standard event framing and application-level metadata.
2. **Why two newlines?** Blank line dispatches the event.
3. **Why json.dumps?** Valid JSON serialization, including escaping embedded newlines.
4. **Can native EventSource POST?** No; use fetch with a streaming parser for POST.
5. **Can a streaming 200 change to 500?** Not after headers are sent.
6. **Does an error erase prior chunks?** No.
7. **Why return after error?** Prevent a false completion event.
8. **Why re-raise cancellation?** Preserve task cancellation semantics.
9. **Does HTTP 200 prove successful generation?** No; check application completion and unexpected EOF.
10. **Are simulated words real tokens?** No.
11. **Does SSE require WebSockets?** No.
12. **What if the connection breaks before an error event?** The client must detect unexpected termination; delivery cannot be guaranteed.

## Status
Concepts and checkpoints completed. Final normal/error/disconnect integration tests were not confirmed. Week 2 closes by learner choice; retain these checks for later.
