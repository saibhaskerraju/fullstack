"""Tests for scripts/init.py, run against a copy of the template."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import init  # noqa: E402

TEMPLATE = Path(__file__).resolve().parents[1]
IGNORED = shutil.ignore_patterns(
    ".git", "node_modules", ".venv", ".next", "__pycache__", ".env.local", "*.pyc"
)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    copy = tmp_path / "repo"
    shutil.copytree(TEMPLATE, copy, ignore=IGNORED)
    return copy


def _all_text(root: Path) -> str:
    """Every text file except factory.json, which names the template on purpose."""
    files = [p for p in init.text_files(root) if p.name != "factory.json"]
    return "\n".join(path.read_text() for path in files)


@pytest.mark.parametrize("value", ["", "web,db", "api,cache", ",", "db,web"])
def test_parse_layers_rejects_invalid_combinations(value: str) -> None:
    with pytest.raises(init.InitError):
        init.parse_layers(value)


@pytest.mark.parametrize("name", ["My-App", "a", "1app", "app_name", "app-"])
def test_validate_name_rejects_bad_names(name: str) -> None:
    with pytest.raises(init.InitError):
        init.validate_name(name)


@pytest.mark.parametrize("abbreviation", ["abc", "toolong", "Myap", "my-ap", "app1"])
def test_validate_abbreviation_rejects_bad_ones(abbreviation: str) -> None:
    with pytest.raises(init.InitError):
        init.validate_abbreviation(abbreviation)


def test_init_names_the_services_after_the_abbreviation(repo: Path) -> None:
    init.main(
        ["my-app", "--abbr", "myap", "--layers", "db,api,web", "--root", str(repo)]
    )

    for layer in ("backend", "frontend"):
        env = (repo / layer / ".env").read_text()
        assert 'OTEL_SERVICE_NAMESPACE="myap"' in env
    assert 'PREFIX = "myap"' in (repo / "infra/setup/setup.py").read_text()


@pytest.mark.parametrize("layers", ["db,api,web", "api"])
def test_init_renames_the_folders_named_after_the_template(
    repo: Path, layers: str
) -> None:
    init.main(["my-app", "--abbr", "myap", "--layers", layers, "--root", str(repo)])

    assert "./bruno/my-app:/bruno" in (repo / "compose.test.yml").read_text()
    assert (repo / "bruno/my-app/health.yml").is_file()
    assert list(repo.rglob("fullstack")) == []


def test_strip_layers_removes_blocks_of_removed_layers_only() -> None:
    text = "a\n# >>> layer:db\nb\n# <<< layer:db\n# >>> layer:api\nc\n# <<< layer:api\n"

    assert init.strip_layers(text, {"db"}) == "a\nc\n"


def test_strip_layers_removes_nested_kept_block_inside_removed_block() -> None:
    text = "# >>> layer:api\na\n# >>> layer:db\nb\n# <<< layer:db\n# <<< layer:api\nc\n"

    assert init.strip_layers(text, {"api"}) == "c\n"


def test_strip_layers_rejects_unclosed_block() -> None:
    with pytest.raises(init.InitError):
        init.strip_layers("# >>> layer:db\nb\n", {"db"})


@pytest.mark.parametrize(
    ("layers", "gone", "present"),
    [
        ("db,api,web", ["scripts"], ["db", "backend/app/db.py", "frontend/proxy.ts"]),
        (
            "api,web",
            ["db", "backend/app/db.py", "backend/app/query_tracing.py"],
            ["frontend", "backend/tests/app_insights.py"],
        ),
        ("api", ["backend/tests/db"], ["backend/tests/test_telemetry.py"]),
        ("db,api", ["frontend", ".devcontainer/frontend"], ["db", "contract"]),
        ("api", ["db", "frontend"], ["backend", "contract"]),
        ("web", ["db", "backend", "contract", "frontend/lib/api"], ["frontend"]),
        ("web", ["codeql/python-policy"], ["codeql/typescript-policy"]),
        ("api", ["codeql/typescript-policy"], ["codeql/python-policy"]),
        ("db", ["backend", "frontend", "compose-container.yml"], ["db"]),
        ("db", ["codeql", "compose.codeql.yml"], ["db"]),
        ("db", ["infra/apps.bicep"], ["infra/migrate.bicep", "infra/setup"]),
        (
            "api,web",
            ["infra/modules/postgres.bicep", "infra/modules/vault.bicep"],
            ["infra/apps.bicep"],
        ),
    ],
)
def test_init_keeps_only_the_requested_layers(
    repo: Path, layers: str, gone: list[str], present: list[str]
) -> None:
    assert (
        init.main(["my-app", "--abbr", "myap", "--layers", layers, "--root", str(repo)])
        == 0
    )

    for relative in gone:
        assert not (repo / relative).exists(), relative
    for relative in present + ["azure-mcp", "decision"]:
        assert (repo / relative).exists(), relative
    text = _all_text(repo)
    assert ">>> layer:" not in text
    assert "<<< layer:" not in text
    assert "fullstack" not in text
    assert "flst" not in text


@pytest.mark.parametrize(
    "layers", ["db,api,web", "api,web", "db,api", "api", "web", "db"]
)
def test_init_leaves_files_ending_in_one_newline(repo: Path, layers: str) -> None:
    init.main(["my-app", "--abbr", "myap", "--layers", layers, "--root", str(repo)])

    tracked = subprocess.run(
        ["git", "ls-files"], cwd=TEMPLATE, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    for path in init.text_files(repo):
        if path.relative_to(repo).as_posix() not in tracked:
            continue
        text = path.read_text(encoding="utf-8")
        assert not text or (text.endswith("\n") and not text.endswith("\n\n")), path


def test_init_writes_manifest(repo: Path) -> None:
    init.main(["my-app", "--abbr", "myap", "--layers", "web,api", "--root", str(repo)])

    manifest = json.loads((repo / "factory.json").read_text())
    assert manifest["name"] == "my-app"
    assert manifest["abbreviation"] == "myap"
    assert manifest["layers"] == ["api", "web"]


def test_init_writes_lf_on_windows(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = Path.write_text

    def as_on_windows(path: Path, text: str, **options: str) -> int:
        """Python on Windows turns every LF into CRLF unless told otherwise."""
        return plain(path, text, **{"newline": "\r\n", **options})

    monkeypatch.setattr(Path, "write_text", as_on_windows)
    init.main(
        ["my-app", "--abbr", "myap", "--layers", "db,api,web", "--root", str(repo)]
    )

    crlf = [path for path in init.text_files(repo) if b"\r\n" in path.read_bytes()]
    assert crlf == []


def test_init_refuses_to_run_twice(repo: Path) -> None:
    init.main(["my-app", "--abbr", "myap", "--layers", "api", "--root", str(repo)])
    shutil.copy(TEMPLATE / "scripts" / "init.py", repo / "init.py")

    assert (
        init.main(["other", "--abbr", "myap", "--layers", "api", "--root", str(repo)])
        == 2
    )


@pytest.mark.parametrize("layers", ["db,api,web", "api,web", "db,api", "web", "db"])
def test_init_leaves_valid_compose_files(repo: Path, layers: str) -> None:
    if shutil.which("docker") is None:
        pytest.skip("docker not installed")
    init.main(["my-app", "--abbr", "myap", "--layers", layers, "--root", str(repo)])
    for template in repo.glob("*/.env"):
        shutil.copy(template, template.with_name(".env.local"))

    for compose in ["compose.yml", "compose.test.yml"]:
        result = subprocess.run(
            ["docker", "compose", "-f", compose, "config", "-q"],
            cwd=repo,
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{compose}: {result.stderr}"


def _run_formatter(folder: Path, runner: str, *args: str) -> None:
    """Run a formatter's check in folder, through npx or uvx."""
    if shutil.which(runner) is None:
        pytest.skip(f"{runner} not installed")
    result = subprocess.run(
        [str(shutil.which(runner)), *args],
        cwd=folder,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


# The longest name allowed: inserting it must not make a line too long.
LONG_NAME = "a-name-of-forty-characters-is-the-limit1"


@pytest.mark.parametrize("name", ["my-app", LONG_NAME])
@pytest.mark.parametrize("layers", ["db,api,web", "api,web", "web"])
def test_init_leaves_a_formatted_frontend(repo: Path, layers: str, name: str) -> None:
    init.main([name, "--abbr", "myap", "--layers", layers, "--root", str(repo)])
    package = json.loads((repo / "frontend/package.json").read_text())
    prettier = f"prettier@{package['devDependencies']['prettier']}"

    _run_formatter(repo / "frontend", "npx", "--yes", prettier, "--check", ".")


@pytest.mark.parametrize("name", ["my-app", LONG_NAME])
@pytest.mark.parametrize("layers", ["db,api,web", "api"])
def test_init_leaves_a_formatted_backend(repo: Path, layers: str, name: str) -> None:
    hooks = (repo / ".pre-commit-config.yaml").read_text()
    version = hooks.partition("astral-sh/ruff:")[2].split()[0]
    init.main([name, "--abbr", "myap", "--layers", layers, "--root", str(repo)])

    ruff = ["uvx", f"ruff@{version}"]
    _run_formatter(repo / "backend", *ruff, "format", "--check", ".")
    _run_formatter(repo / "backend", *ruff, "check", "--no-fix", ".")
