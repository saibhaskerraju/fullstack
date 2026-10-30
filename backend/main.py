import logging

import uvicorn
from fastapi import APIRouter, FastAPI

import settings
import telemetry

app = FastAPI()
telemetry.setup(app)
api = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)


@app.get("/")
async def read_root():
    logger.info("root request received")
    return {"message": "Hello, FastAPI!"}


@api.get("/health")
async def health():
    return {"message": "OK, I am healthy"}


app.include_router(api)


if __name__ == "__main__":
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
