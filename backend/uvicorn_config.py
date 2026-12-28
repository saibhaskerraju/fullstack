"""Production entrypoint. For reload while developing, use ``make run``."""

import uvicorn

from app.settings import HOST, LOG_LEVEL, PORT

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        log_level=LOG_LEVEL,
        proxy_headers=False,
    )
