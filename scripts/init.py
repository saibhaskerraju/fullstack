"""Turn the fullstack template into an app with only the layers it needs.

Usage: python scripts/init.py <name> --abbr <abbr> --layers db,api,web
       [--template-commit SHA]

- removes the folders and files of every layer the app does not use;
- strips ``>>> layer:<name>`` ... ``<<< layer:<name>`` blocks of removed layers
  from every text file and drops the marker lines of kept layers;
- renames ``fullstack`` to the app name, and ``flst`` to its abbreviation, which
  starts every name in Azure and App Insights;
- writes ``factory.json`` recording the name, abbreviation, layers and template commit;
- removes itself (the ``template`` layer is always removed).

Standard library only, so it runs in a plain python:3.12 container.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

LAYERS = ("db", "api", "web")
TEMPLATE_NAME = "fullstack"
TEMPLATE_ABBREVIATION = "flst"
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,38}[a-z0-9]$")
ABBREVIATION_PATTERN = re.compile(r"^[a-z]{4,6}$")
MARKER = re.compile(r"(>>>|<<<) layer:([a-z]+)")
SKIPPED_DIRS = {".git", "node_modules", ".venv", ".next", "__pycache__"}

LAYER_PATHS = {
    "db": [
        "db",
        "infra/modules/postgres.bicep",
        "infra/modules/vault.bicep",
        "infra/migrate.bicep",
        "backend/app/db.py",
        "backend/app/query_tracing.py",
        "backend/app/routers/database_health.py",
        "backend/tests/db",
        "bruno/fullstack/health-db.yml",
        "decision/002-database-postgres-flyway-sqlalchemy.md",
    ],
    "api": [
        "backend",
        "contract",
        "bruno",
        "perf",
        ".devcontainer/backend",
        "codeql/python-policy",
        "codeql/python-tests",
        "frontend/proxy.ts",
        "frontend/lib/api",
        "frontend/components/health-status.tsx",
        "frontend/components/health-status.test.tsx",
        "decision/005-api-conventions.md",
        "decision/009-performance-tier.md",
    ],
    "web": [
        "frontend",
        ".devcontainer/frontend",
        "codeql/typescript-policy",
        "codeql/typescript-tests",
        "decision/003-client-side-rendering.md",
    ],
    # Kept when the app has a backend or a frontend.
    "code": [
        "compose-container.yml",
        ".devcontainer",
        "codeql",
        "compose.codeql.yml",
        "infra/apps.bicep",
        "decision/007-codeql.md",
        "decision/008-test-tiers.md",
    ],
    # Always removed: the template's own tooling, and the worked example every
    # layer's CLAUDE.md documents. An app starts with no resource of its own.
    "template": [
        "scripts/init.py",
        "scripts/test_init.py",
        "scripts/__pycache__",
        "docs/plans/test-tiers.md",
        "db/migrations/V002__create_todos.sql",
        "backend/app/models/todos.py",
        "backend/app/schemas/todos.py",
        "backend/app/repositories/todos.py",
        "backend/app/services/todos.py",
        "backend/app/routers/todos.py",
        "backend/tests/db/test_todos.py",
        "bruno/fullstack/todos",
        "perf/todos.js",
        "frontend/lib/api/todos.ts",
        "frontend/lib/api/todos.test.ts",
        "frontend/app/todos",
        "frontend/components/todo-form.tsx",
        "frontend/components/todo-list.tsx",
        "frontend/components/todo-list.test.tsx",
        "frontend/e2e/todos.spec.ts",
    ],
}


class InitError(Exception):
    """The requested name or layers are not valid."""


def parse_layers(value: str) -> set[str]:
    """Parse and validate a comma-separated layer list."""
    layers = {layer.strip() for layer in value.split(",") if layer.strip()}
    unknown = layers - set(LAYERS)
    if unknown:
        raise InitError(f"unknown layers: {', '.join(sorted(unknown))}")
    if not layers:
        raise InitError("at least one layer is required")
    if {"web", "db"} <= layers and "api" not in layers:
        raise InitError("web + db needs api: the browser reaches data only via /api")
    return layers


def validate_name(name: str) -> str:
    """Return the app name if it is a valid lowercase slug."""
    if not NAME_PATTERN.match(name):
        raise InitError(
            "name must be 3-40 chars of a-z, 0-9 and '-', starting with a letter"
        )
    return name


def validate_abbreviation(abbreviation: str) -> str:
    """Return the abbreviation if it is short enough for every Azure name."""
    if not ABBREVIATION_PATTERN.match(abbreviation):
        raise InitError("the abbreviation must be 4 to 6 lowercase letters")
    return abbreviation


def text_files(root: Path) -> list[Path]:
    """Every UTF-8 text file in the repo, outside generated and VCS folders."""
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or SKIPPED_DIRS & set(path.relative_to(root).parts):
            continue
        try:
            path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        files.append(path)
    return files


def strip_layers(text: str, removed: set[str]) -> str:
    """Drop blocks of removed layers and the marker lines of every layer."""
    kept_lines: list[str] = []
    open_removed: list[str] = []
    for line in text.splitlines(keepends=True):
        marker = MARKER.search(line)
        if marker:
            kind, layer = marker.groups()
            if layer in removed:
                if kind == ">>>":
                    open_removed.append(layer)
                elif open_removed and open_removed[-1] == layer:
                    open_removed.pop()
            continue
        if not open_removed:
            kept_lines.append(line)
    if open_removed:
        raise InitError(f"unclosed layer block: {open_removed[-1]}")
    return "".join(kept_lines)


def rename(text: str, name: str, abbreviation: str) -> str:
    """Replace the template name, keeping a capitalised variant capitalised."""
    text = text.replace(TEMPLATE_ABBREVIATION, abbreviation)
    title = name.replace("-", " ").title()
    return text.replace(TEMPLATE_NAME, name).replace(TEMPLATE_NAME.capitalize(), title)


def remove_paths(root: Path, removed: set[str]) -> None:
    """Delete the files and folders that belong to removed layers."""
    for layer in sorted(removed):
        for relative in LAYER_PATHS[layer]:
            path = root / relative
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
    scripts = root / "scripts"
    if scripts.is_dir() and not any(scripts.iterdir()):
        scripts.rmdir()


def rename_paths(root: Path, name: str) -> None:
    """Rename folders called after the template, e.g. bruno/fullstack."""
    for path in sorted(root.rglob(TEMPLATE_NAME)):
        if not SKIPPED_DIRS & set(path.relative_to(root).parts):
            path.rename(path.with_name(name))


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 with the repo's LF line endings, on Windows too (see .gitattributes)."""
    path.write_text(text, encoding="utf-8", newline="\n")


def write_manifest(
    root: Path, name: str, abbreviation: str, layers: set[str], commit: str
) -> None:
    """Record what the app was built from in factory.json."""
    manifest = {
        "name": name,
        "abbreviation": abbreviation,
        "layers": [layer for layer in LAYERS if layer in layers],
        "template": {"name": TEMPLATE_NAME, "commit": commit},
        "specs": [],
    }
    write_text(root / "factory.json", json.dumps(manifest, indent=2) + "\n")


def end_with_one_newline(text: str) -> str:
    """Drop the blank lines a removed final block leaves; end in one newline."""
    return text.rstrip("\n") + "\n" if text.strip() else text


def init(
    root: Path, name: str, abbreviation: str, layers: set[str], commit: str
) -> None:
    """Apply the whole transformation to the repo at root."""
    if (root / "factory.json").exists():
        raise InitError("factory.json exists: this repo was already initialised")
    removed = (set(LAYERS) - layers) | {"template"}
    if not {"api", "web"} & layers:
        removed.add("code")
    remove_paths(root, removed)
    rename_paths(root, name)
    for path in text_files(root):
        original = path.read_text(encoding="utf-8")
        updated = rename(strip_layers(original, removed), name, abbreviation)
        if updated != original:
            updated = end_with_one_newline(updated)
            write_text(path, updated)
    write_manifest(root, name, abbreviation, layers, commit)


def next_steps(layers: set[str]) -> list[str]:
    """What to run after init; task verify compares generated files with git."""
    steps = ["task contract:update"] if "api" in layers else []
    return [*steps, 'git add -A; git commit -m "chore: initialise the app"']


def main(argv: list[str]) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name")
    parser.add_argument("--abbr", required=True, help="4 to 6 lowercase letters")
    parser.add_argument("--layers", required=True, help="comma list of db,api,web")
    parser.add_argument("--template-commit", default="unknown")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        layers = parse_layers(args.layers)
        name = validate_name(args.name)
        abbreviation = validate_abbreviation(args.abbr)
        init(args.root, name, abbreviation, layers, args.template_commit)
    except InitError as error:
        print(f"init: {error}", file=sys.stderr)
        return 2
    print(f"Initialised {args.name} with layers: {', '.join(sorted(layers))}. Next:")
    for n, step in enumerate(next_steps(layers), 1):
        print(f"  {n}. {step}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
