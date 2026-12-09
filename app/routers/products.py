from fastapi import APIRouter

from app.schemas.products import ProductResponse
from app.services.product_service import fetch_product

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

@router.get("/{prod_id}", response_model=ProductResponse)
async def get_product(prod_id: int) -> ProductResponse:
    response = await fetch_product(prod_id)
    return ProductResponse(
        id=response["id"],
        title=response["title"]
    )
