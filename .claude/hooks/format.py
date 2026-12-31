"""Format the one file Claude just wrote, with this repo's own formatters.

Wired as a PostToolUse hook on Write|Edit in `.claude/settings.json`. Its point
is that `task check` should never fail on formatting: the same tools that
pre-commit runs (`ruff format`, `prettier`, `sqlfluff format`) run here, at the
moment of the edit, on that file alone.

It calls the formatter images directly rather than going through pre-commit,
which is about ten times slower per file because it resolves the whole hook
environment first. That means the image versions below are pinned twice: when
you bump one in `.pre-commit-config.yaml`, bump it here too. Nothing enforces
that, and nothing needs to -- pre-commit is the gate, so the worst a stale pin
here can do is format with an older version and leave the gate to correct it.

Never blocks: a missing Docker, an unbuilt image or a syntax error the formatter
cannot parse leaves the file as it is and the turn carries on. The gate that
must not be bypassed is pre-commit, not this.
"""

import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MOUNT = str(ROOT).replace("\\", "/")

# >>> layer:api
RUFF = "ghcr.io/astral-sh/ruff:0.14.3"
# <<< layer:api
# >>> layer:db
SQLFLUFF = "sqlfluff/sqlfluff:4.6.1"
# <<< layer:db
# >>> layer:web
FRONTEND_DEV = "fullstack-frontend-dev"

PRETTIER_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".mjs", ".json", ".css", ".md"})
# Mirrors the `exclude:` of the prettier hook in .pre-commit-config.yaml.
PRETTIER_EXCLUDED = frozenset({"package-lock.json", "AGENTS.md", "CLAUDE.md"})
# <<< layer:web


def _docker(image: str, *args: str) -> list[str]:
    """One throwaway container with the repo mounted where pre-commit mounts it."""
    return [
        *("docker", "run", "--rm", "--network", "none"),
        *("-v", f"{MOUNT}:/src", "-w", "/src"),
        image,
        *args,
    ]


def commands_for(relative: str) -> list[list[str]]:
    """The formatters this repo runs on `relative`, in the order pre-commit runs them."""
    suffix = pathlib.PurePosixPath(relative).suffix
    # >>> layer:api
    if relative.startswith("backend/") and suffix == ".py":
        config = ("--config", "backend/pyproject.toml")
        return [
            _docker(RUFF, "check", "--fix", *config, relative),
            _docker(RUFF, "format", *config, relative),
        ]
    # <<< layer:api
    # >>> layer:web
    if (
        relative.startswith("frontend/")
        and suffix in PRETTIER_SUFFIXES
        and pathlib.PurePosixPath(relative).name not in PRETTIER_EXCLUDED
    ):
        prettier = "/app/node_modules/.bin/prettier"
        return [_docker(FRONTEND_DEV, prettier, "--write", relative)]
    # <<< layer:web
    # >>> layer:db
    if relative.startswith("db/") and suffix == ".sql":
        config = ("--config", "db/.sqlfluff", "--processes", "1")
        return [_docker(SQLFLUFF, "format", *config, relative)]
    # <<< layer:db
    return []


def _relative(raw: str) -> str | None:
    """`raw` as a repo-relative POSIX path, or None if it is outside the repo."""
    try:
        return pathlib.Path(raw).resolve().relative_to(ROOT).as_posix()
    except (OSError, ValueError):
        return None


def _digest(path: pathlib.Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 0
    response = event.get("tool_response") or {}
    raw = response.get("filePath") or (event.get("tool_input") or {}).get("file_path")
    if not isinstance(raw, str):
        return 0

    relative = _relative(raw)
    if relative is None:
        return 0
    commands = commands_for(relative)
    if not commands:
        return 0

    absolute = ROOT / relative
    before = _digest(absolute)
    for command in commands:
        try:
            subprocess.run(command, cwd=ROOT, capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return 0

    if before is not None and _digest(absolute) != before:
        print(
            json.dumps(
                {
                    "systemMessage": f"Formatted {relative}",
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": (
                            f"{relative} was reformatted on disk by this repo's "
                            "formatter. Re-read it before editing it again."
                        ),
                    },
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
