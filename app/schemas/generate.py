from typing import Literal

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=5000)
    model: Literal["gpt", "llama", "opus"] = "llama"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=500, ge=1, le=4096)


class GenerateResponse(BaseModel):
    prompt: str 
    model: str
    response: str


class BatchGenerateRequest(BaseModel):
    prompts: list[str] = Field(min_length=1, max_length=10)
    model: Literal["gpt", "opus", "llama"] = "llama"
    
class BatchGenerateResponse(BaseModel):
    model: str
    total_prompts: int
    responses: list[str]
