"""Production entrypoint. For reload while developing, use ``make run``."""

import uvicorn

from app.settings import HOST, PORT

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        log_level="info",
        proxy_headers=False,
    )
