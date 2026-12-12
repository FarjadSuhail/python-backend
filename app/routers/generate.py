from fastapi import APIRouter

from app.schemas.generate import GenerateRequest, GenerateResponse
from app.services.llm_service import generate_text

from app.schemas.generate import (
    BatchGenerateRequest,
    BatchGenerateResponse
)

from app.services.llm_service import generate_batch_text

router = APIRouter(prefix="/generate", tags=["Generation"])


@router.post("", response_model=GenerateResponse)
async def generate(request: GenerateRequest) -> GenerateResponse:
    response = await generate_text(request.prompt, request.model)
    return GenerateResponse(
        prompt=request.prompt,
        model=request.model,
        response=response,
    )

@router.post("/batch", response_model=BatchGenerateResponse)
async def generate(
    request: BatchGenerateRequest
    ) -> BatchGenerateResponse:
    response = await generate_batch_text(
        request.prompts, 
        request.model
    )
    return BatchGenerateResponse(
        model= request.model,
        total_prompts= len(request.prompts),
        responses =request.prompts
    )
