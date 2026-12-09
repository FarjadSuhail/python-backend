from fastapi import APIRouter

from app.schemas.generate import GenerateRequest, GenerateResponse
from app.services.llm_service import generate_text

router = APIRouter(prefix="/generate", tags=["Generation"])


@router.post("", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    response = await generate_text(request.prompt, request.model)
    return GenerateResponse(
        prompt=request.prompt,
        model=request.model,
        response=response,
    )
