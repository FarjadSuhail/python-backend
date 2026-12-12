import asyncio
from collections.abc import AsyncIterator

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
