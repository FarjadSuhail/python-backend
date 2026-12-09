import httpx

BASE_URL = "https://dummyjson.com"
async def fetch_product(prod_id: int) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{BASE_URL}/products/{prod_id}"
        )

        response.raise_for_status()

        data= response.json()

        return data