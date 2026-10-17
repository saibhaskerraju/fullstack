import os


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(f"Environment variable {name} is not set")
    return value


ENV_MODE = _require_env("ENV_MODE")
PORT = int(_require_env("PORT"))
HOST = _require_env("HOST")

OPENAI_BASE_URL = _require_env("OPENAI_BASE_URL")
OPENAI_API_KEY = _require_env("OPENAI_API_KEY")
OPENAI_MODEL_NAME = _require_env("OPENAI_MODEL_NAME")

# Hardcoded for now; may move to env later.
TEMPERATURE = 1.0
TOP_P = 0.95
MAX_TOKENS = 512
