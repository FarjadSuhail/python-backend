from fastapi import APIRouter

from app.schemas.users import UserResponse
from app.services.user_service import fetch_user
from app.dependencies import get_http_client
from fastapi import Request
from fastapi import Depends
import httpx

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)

# @router.get("/{user_id}", response_model=UserResponse)
# async def get_user(user_id: int, request: Request) -> UserResponse:
    
#     client = request.app.state.http_client
#     response = await fetch_user(user_id, client)
#     print(response)
#     return UserResponse(
#         id = response["id"],
#         name = response["name"],
#         email = response["email"],
#     )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, client: httpx.AsyncClient = Depends(get_http_client)) -> UserResponse:
    
    response = await fetch_user(user_id, client)
    print(response)
    return UserResponse(
        id = response["id"],
        name = response["name"],
        email = response["email"],
    )