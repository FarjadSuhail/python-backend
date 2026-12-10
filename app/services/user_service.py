import httpx

BASE_URL = "https://jsonplaceholder.typicode.com"

# async def fetch_user(user_id: int) -> dict:
#     async with httpx.AsyncClient(timeout=10.0) as client:
#         response = await client.get(
#             f"{BASE_URL}/users/{user_id}"
#         )

#         response.raise_for_status()

#         data = response.json()

#         return data


async def fetch_user(user_id: int,
                     client: httpx.AsyncClient
                     ) -> dict:
    response = await client.get(
        f"{BASE_URL}/users/{user_id}"
    )

    response.raise_for_status()
    data = response.json()

    return data