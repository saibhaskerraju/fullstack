"""Write the OpenAPI schema to contract/openapi.json, the frontend's type source.

Usage: python scripts/export_openapi.py [output-path]
Placeholder settings are used because exporting never connects to anything.
"""

import json
import os
import sys
from pathlib import Path

PLACEHOLDER_SETTINGS = {
    "ENV_MODE": "export",
    "HOST": "127.0.0.1",
    "PORT": "8000",
    "OTEL_SERVICE_NAMESPACE": "export",
    "OTEL_SERVICE_NAME": "export",
    "DATABASE_URL": "postgresql+psycopg://export:export@localhost:5432/export",
}
DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "contract" / "openapi.json"


def main() -> None:
    """Export the schema of app.main:app as stable, sorted JSON."""
    for name, value in PLACEHOLDER_SETTINGS.items():
        os.environ[name] = value
    os.environ.pop("APPLICATIONINSIGHTS_CONNECTION_STRING", None)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.main import app

    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
