from fastapi import APIRouter

from app.schemas.users import UserResponse
from app.services.user_service import fetch_user

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int) -> UserResponse:
    response = await fetch_user(user_id)
    print(response)
    return UserResponse(
        id = response["id"],
        name = response["name"],
        email = response["email"],
    )