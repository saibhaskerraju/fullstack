import subprocess

from fastapi import FastAPI

app = FastAPI()


@app.get("/ping")
async def ping(host: str):
    command = "ping -c 1 " + host
    subprocess.run(command, shell=True)
