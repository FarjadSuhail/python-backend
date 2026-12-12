# def generate_words(sentence: str):
#     print("*")
#     yield from sentence.split()


# if __name__ == "__main__":
#     for word in generate_words("AI engineering is interesting"):
#         # print(word)
#         pass


import asyncio
from collections.abc import AsyncIterator

# generator
async def generate_words(sentence: str) -> AsyncIterator[str]:
    for word in sentence.split():
        await asyncio.sleep(0.5)
        yield word

# consumer
async def main():
    async for word in generate_words("AI engineering is interesting"):
        print(word)


if __name__ == "__main__":
    asyncio.run(main())