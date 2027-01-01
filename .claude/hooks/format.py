"""Format the one file Claude just wrote, with this repo's own formatters.

Wired as a PostToolUse hook on Write|Edit|Bash in `.claude/settings.json`. Its
point is that `task check` should never fail on formatting: the same tools that
pre-commit runs (`ruff format`, `prettier`, `sqlfluff format`) run here, at the
moment of the edit, on those files alone.

Bash is in the matcher because a heredoc that rewrites a file is as common in
this repo as an Edit, and a formatter that misses the commoner path is close to
useless. The harness reports those files in `tool_response.bashEditDiff`, which
needs `bashEditDiffEnabled`. It is set in `.claude/settings.json`, but a project
file can only turn it on in auto and bypassPermissions modes; in default mode it
has to come from `~/.claude/settings.json`. Without it this hook still covers
Write and Edit, and pre-commit still covers everything.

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

MAX_FILES = 50

# >>> layer:api
RUFF ="ghcr.io/astral-sh/ruff:0.14.3"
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


def written_paths(event: dict[str, object]) -> list[str]:
    """Every file this tool call wrote, however the harness reported it.

    Write and Edit name one file. Bash names each file its command changed, in
    ``tool_response.bashEditDiff.files[].filePath`` -- the reason this hook
    matches Bash at all, since a heredoc that rewrites a file is as common here
    as an Edit and was missed entirely while the matcher was Write|Edit.
    """
    response = event.get("tool_response")
    response = response if isinstance(response, dict) else {}

    diff = response.get("bashEditDiff")
    if isinstance(diff, dict) and isinstance(diff.get("files"), list):
        return [
            entry["filePath"]
            for entry in diff["files"]
            if isinstance(entry, dict) and isinstance(entry.get("filePath"), str)
        ]

    tool_input = event.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    raw = response.get("filePath") or tool_input.get("file_path")
    return [raw] if isinstance(raw, str) else []


def _format(relative: str) -> bool:
    """Run this repo's formatters on one file. True if the file changed."""
    commands = commands_for(relative)
    if not commands:
        return False
    absolute = ROOT / relative
    before = _digest(absolute)
    for command in commands:
        try:
            subprocess.run(command, cwd=ROOT, capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return False
    return before is not None and _digest(absolute) != before


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 0

    # One Bash command can touch a whole tree. Formatting is per-file and each
    # file costs a container, so cap the work a single call can start.
    candidates = [_relative(raw) for raw in written_paths(event)[:MAX_FILES]]
    changed = sorted({rel for rel in candidates if rel is not None and _format(rel)})
    if not changed:
        return 0

    listed = ", ".join(changed)
    print(
        json.dumps(
            {
                "systemMessage": f"Formatted {listed}",
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": (
                        f"Reformatted on disk by this repo's formatter: {listed}. "
                        "Re-read before editing again."
                    ),
                },
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
