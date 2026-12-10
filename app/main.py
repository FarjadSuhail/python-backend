from fastapi import FastAPI
from contextlib import asynccontextmanager
import httpx


from app.routers.generate import router as generate_router
from app.routers.users import router as users_router
from app.routers.products import router as products_router

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     app.state.http_client = httpx.AsyncClient()
#     yield

#     await app.state.http_client.aclose()

# @asynccontextmanager
# async def lifespan(app: FastAPI):

#     async with httpx.AsyncClient(timeout=10.0) as client:
#         app.state.http_client = client

#         yield

# max_connections=100	Maximum number of connections in the pool
# max_keepalive_connections=20	Maximum number of idle connections retained for reuse
# timeout=10.0	Timeout configuration for network operations, including waiting for a pooled connection

@asynccontextmanager
async def lifespan(app: FastAPI):

    limits = httpx.Limits(
        max_connections=100,
        max_keepalive_connections=20
    )

    async with httpx.AsyncClient(
        timeout=10.0,
        limits=limits
    ) as client:

        app.state.http_client = client

        yield

app = FastAPI(title="AI Backend Toolkit",
               version="0.1.0",
               lifespan=lifespan)

app.include_router(generate_router)
app.include_router(users_router)
app.include_router(products_router)

MODELS = ["gpt", "llama", "opus"]


@app.get("/")
def welcome():
    return {"message": "Welcome to AI Backend Toolkit"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/version")
def get_version():
    return {"version": app.version}


@app.get("/models")
def list_models():
    return {"models": MODELS}


@app.get("/models/{model_id}")
def get_model(model_id: str):
    return {"model_id": model_id, "available": model_id in MODELS}


@app.get("/search")
def search(query: str, limit: int = 5):
    return {"query": query, "limit": limit}

