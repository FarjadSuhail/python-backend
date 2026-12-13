import asyncio
from collections.abc import AsyncIterator
import json

async def generate_text(prompt: str, model: str) -> str:
    await asyncio.sleep(2)
    return f"Simulated response from {model}: {prompt}"


async def generate_batch_text(

    prompts: list[str],
    model: str) -> list[str]:
    
    
    tasks = [
        generate_text(prompt, model)
        for prompt in prompts]

    # results = await asyncio.gather(*tasks)
    # for exception handling
    results = await asyncio.gather(
        *tasks,
        return_exceptions=True
    )
    return results

async def generate_stream_text(
    prompt: str,
    model: str) -> AsyncIterator[str]:
    
    text = f"Simulated response from {model}: {prompt}"
    for word in text.split():
        await asyncio.sleep(0.3)
        yield word + " "

# async def generate_sse_text(
#     prompt: str,
#     model: str) -> AsyncIterator[str]:
    
#     text = f"Simulated response from {model}: {prompt}"

#     yield f"event: start\ndata: Generation started\n\n"
#     for word in text.split():
#         await asyncio.sleep(0.3)
#         yield f"event: token\ndata: {word}\n\n"

#     yield f"event: done\ndata: Generation completed\n\n"
    
import json
import asyncio
from collections.abc import AsyncIterator


async def generate_sse_text(
    prompt: str,
    model: str
) -> AsyncIterator[str]:

    text = f"Simulated response from {model}: {prompt}"
    words = text.split()

    start_payload = {
        "status": "started",
        "model": model
    }

    yield f"event: start\ndata: {json.dumps(start_payload)}\n\n"

    try:
        for index, word in enumerate(words):
            await asyncio.sleep(0.3)

            token_payload = {
                "content": word + " ",
                "index": index
            }

            yield f"event: token\ndata: {json.dumps(token_payload)}\n\n"

    except RuntimeError as error:
        error_payload = {
            "message": str(error)
        }

        yield f"event: error\ndata: {json.dumps(error_payload)}\n\n"
        return

    except asyncio.CancelledError:
        print("Generation cancelled")
        raise

    done_payload = {
        "status": "completed",
        "total_chunks": len(words)
    }

    yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"