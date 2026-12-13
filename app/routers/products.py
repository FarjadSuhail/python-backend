from fastapi import APIRouter

from fastapi import Request

from fastapi import Depends

import httpx
from app.schemas.products import ProductResponse
from app.services.product_service import fetch_product
from app.dependencies import get_http_client

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

# @router.get("/{prod_id}", response_model=ProductResponse)
# async def get_product(prod_id: int, request: Request) -> ProductResponse:
#     client = request.app.state.http_client
#     response = await fetch_product(prod_id, client)
#     return ProductResponse(
#         id=response["id"],
#         title=response["title"]
#     )


@router.get("/{prod_id}", response_model=ProductResponse)
async def get_product(prod_id: int, client: httpx.AsyncClient = Depends(get_http_client)) -> ProductResponse:
    
    response = await fetch_product(prod_id, client)
    return ProductResponse(
        id=response["id"],
        title=response["title"]
    )
