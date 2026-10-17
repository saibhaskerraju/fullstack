import uvicorn
from fastapi import APIRouter, FastAPI

import settings

app = FastAPI()
api = APIRouter(prefix="/api")


@app.get("/")
async def read_root():
    return {"message": "Hello, FastAPI!"}


@api.get("/health")
async def health():
    return {"message": "OK, I am healthy"}


app.include_router(api)


if __name__ == "__main__":
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
