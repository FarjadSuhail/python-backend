import asyncio


async def generate_text(prompt: str, model: str) -> str:
    await asyncio.sleep(2)
    return f"Simulated response from {model}: {prompt}"
