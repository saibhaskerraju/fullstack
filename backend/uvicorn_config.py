"""Production entrypoint: uvicorn with reload only when ENV_MODE=local."""

import uvicorn

from app.settings import ENV_MODE, HOST, PORT

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        log_level="info",
        reload=ENV_MODE == "local",
        proxy_headers=ENV_MODE == "local",
    )
