from fastapi import APIRouter

from fastapi import Request

from app.schemas.products import ProductResponse
from app.services.product_service import fetch_product

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

@router.get("/{prod_id}", response_model=ProductResponse)
async def get_product(prod_id: int, request: Request) -> ProductResponse:
    client = request.app.state.http_client
    response = await fetch_product(prod_id, client)
    return ProductResponse(
        id=response["id"],
        title=response["title"]
    )
