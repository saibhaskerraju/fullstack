import subprocess

from fastapi import FastAPI

app = FastAPI()


@app.get("/version")
async def version():
    subprocess.run(["git", "--version"])
