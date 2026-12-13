from fastapi import APIRouter

from app.schemas.generate import GenerateRequest, GenerateResponse
from app.services.llm_service import generate_text

from app.schemas.generate import (
    BatchGenerateRequest,
    BatchGenerateResponse
)

from app.services.llm_service import generate_batch_text

from fastapi.responses import StreamingResponse
from app.services.llm_service import generate_stream_text

from app.services.llm_service import generate_sse_text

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
        responses =response
    )

@router.post("/stream")
async def generate_stream(request: GenerateRequest) -> StreamingResponse:
    response = generate_stream_text(request.prompt, request.model)

    return StreamingResponse(
        content = response,
        media_type = "text/plain"
    )

@router.post("/sse")
async def generate_sse(
    request: GenerateRequest) -> StreamingResponse:
    response = generate_sse_text(request.prompt, request.model)

    return StreamingResponse(
        content = response,
        media_type= "text/event-stream"
    )
