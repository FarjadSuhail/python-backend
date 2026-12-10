import httpx

BASE_URL = "https://dummyjson.com"

# async def fetch_product(prod_id: int) -> dict:
#     async with httpx.AsyncClient() as client:
#         response = await client.get(
#             f"{BASE_URL}/products/{prod_id}"
#         )

#         response.raise_for_status()

#         data= response.json()

#         return data


async def fetch_product(prod_id: int,
                        client: httpx.AsyncClient
                        ) -> dict:
    response = await client.get(
        f"{BASE_URL}/products/{prod_id}"
    )
    # data = response.raise_for_status()
    
    # return data

    response.raise_for_status()
    
    return response.json()