"""Tests for setup.py. Azure and GitHub are replaced: nothing here signs in."""

import json
import sys
from pathlib import Path

import pytest
import setup

REPO = "octo/app"
ACCOUNT = {
    "id": "the-subscription",
    "name": "Dev",
    "tenantId": "the-tenant",
    "user": {"name": "someone"},
}
TELEMETRY = "InstrumentationKey=1;IngestionEndpoint=https://x/"
MCP_SECRET = "made~up.value"
LIMITED = {"deployment_branch_policy": {"custom_branch_policies": True}}


class Cloud:
    """Stands in for `az` and `gh`: remembers each command, answers from a table."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None, dict[str, str]]] = []
        self.missing: set[str] = set()
        self.answers: dict[str, object] = {
            "az account show": ACCOUNT,
            "az group exists": False,
            "az group show": {
                "id": "/rg",
                "location": "northeurope",
                "tags": {"project": setup.PROJECT},
            },
            "az keyvault list": [{"name": "kv-1"}],
            "az rest": {"value": []},
            "az resource list": [],
            "az deployment sub": _outputs(githubClientId="github-id"),
            "az deployment group": _outputs(appInsightsConnectionString=TELEMETRY),
            "az ad app list": [],
            "az ad app create": {"appId": "mcp-id"},
            "az ad app credential": {"password": MCP_SECRET},
            "az ad sp list": [],
            "az ad sp create": {"id": "principal"},
            f"gh api repos/{REPO}/actions/oidc": {
                "use_default": True,
                "sub_claim_prefix": "repo:octo@1/app@2",
            },
            f"gh api repos/{REPO}/environments/dev/deployment": {"branch_policies": []},
            f"gh api repos/{REPO}/environments/dev": LIMITED,
            f"gh api repos/{REPO}": {"permissions": {"admin": True}},
        }

    def run(self, *command: str, stdin: str | None = None, **env: str) -> str:
        line = " ".join(command)
        self.calls.append((line, stdin, env))
        matches = [start for start in self.answers if line.startswith(start)]
        return json.dumps(self.answers[max(matches, key=len)]) if matches else ""

    def succeeds(self, *command: str) -> bool:
        return " ".join(command) not in self.missing

    def find(self, start: str) -> list[tuple[str, str | None, dict[str, str]]]:
        return [call for call in self.calls if call[0].startswith(start)]

    def position(self, start: str) -> int:
        return next(i for i, call in enumerate(self.calls) if call[0].startswith(start))


def _outputs(**values: str) -> dict:
    return {"properties": {"outputs": {k: {"value": v} for k, v in values.items()}}}


@pytest.fixture
def cloud(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Cloud:
    fake = Cloud()
    monkeypatch.setattr(setup, "run", fake.run)
    monkeypatch.setattr(setup, "succeeds", fake.succeeds)
    monkeypatch.setattr(setup, "ENV_FILES", tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    for name in ("TENANT", "SUBSCRIPTION", "LOCATION", "GITHUB_SUBJECT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("RENEW_MCP_SECRET", raising=False)
    monkeypatch.setenv("REPO", f"https://github.com/{REPO}.git")
    monkeypatch.setenv("ALLOWED_IP_RANGES", "203.0.113.4")
    for name in ("backend", "frontend"):
        (tmp_path / name).write_text(
            '# Telemetry\nAPPLICATIONINSIGHTS_CONNECTION_STRING=""\n'
            'OTEL_SERVICE_NAMESPACE="old"\nPORT="1"\n'
        )
    (tmp_path / "azure-mcp").write_text('AZURE_CLIENT_ID=""\nAZURE_CLIENT_SECRET=""\n')
    return fake


@pytest.mark.parametrize(
    "value",
    [
        "https://github.com/octo/my.app",
        "https://github.com/octo/my.app.git\n",
        "git@github.com:octo/my.app.git",
        "octo/my.app",
    ],
)
def test_repository_from_any_form_of_remote(value: str) -> None:
    assert setup.repository(value) == "octo/my.app"


def test_repository_missing() -> None:
    with pytest.raises(setup.SetupError, match="REPO="):
        setup.repository("")


@pytest.mark.parametrize("prefix", ["repo:octo@1/app@2", "repo:octo@1/app@2:"])
def test_subject_uses_the_prefix_github_reports(cloud: Cloud, prefix: str) -> None:
    cloud.answers[f"gh api repos/{REPO}/actions/oidc"]["sub_claim_prefix"] = prefix

    assert setup.subject(REPO) == "repo:octo@1/app@2:environment:dev"


def test_subject_refuses_a_custom_format(cloud: Cloud) -> None:
    cloud.answers[f"gh api repos/{REPO}/actions/oidc"]["use_default"] = False

    with pytest.raises(setup.SetupError, match="GITHUB_SUBJECT"):
        setup.subject(REPO)


# >>> layer:web
def test_ip_ranges_are_normalised() -> None:
    value = " 203.0.113.4, 198.51.100.0/24 ,"

    assert setup.ip_ranges(value) == "203.0.113.4/32,198.51.100.0/24"


@pytest.mark.parametrize("value", ["home", "203.0.113.4/24", "::1"])
def test_ip_ranges_refused(value: str) -> None:
    with pytest.raises(setup.SetupError, match="ALLOWED_IP_RANGES"):
        setup.ip_ranges(value)


@pytest.mark.parametrize(
    ("present", "chosen"),
    [
        ([], "0.0.0.0/0"),
        ([{"tags": {"allowed-ip-ranges": ""}}], "0.0.0.0/0"),
        ([{"tags": {"allowed-ip-ranges": "203.0.113.4/32"}}], "203.0.113.4/32"),
    ],
)
def test_the_frontend_is_open_to_everyone_unless_it_was_limited(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, present: list, chosen: str
) -> None:
    monkeypatch.delenv("ALLOWED_IP_RANGES")
    cloud.answers["az resource list"] = present

    assert setup.chosen_ip_ranges() == chosen


# <<< layer:web
# >>> layer:db
def test_first_run_writes_a_password_without_showing_it(
    cloud: Cloud, capsys: pytest.CaptureFixture[str]
) -> None:
    setup.setup()

    (_, _, env) = cloud.find("az deployment sub")[0]
    password = env["NEW_POSTGRES_PASSWORD"]
    assert len(password) == 40
    assert password not in "".join(line for line, _, _ in cloud.calls)
    assert password not in capsys.readouterr().out


def test_later_runs_keep_the_password(cloud: Cloud) -> None:
    cloud.answers["az group exists"] = True
    cloud.answers["az rest"] = {"value": [{"name": "postgres-password"}]}

    setup.setup()

    assert cloud.find("az deployment sub")[0][2]["NEW_POSTGRES_PASSWORD"] == ""


# <<< layer:db
def test_setup_connects_everything(cloud: Cloud, tmp_path: Path) -> None:
    setup.setup()

    foundation = cloud.find("az deployment sub")[0][2]
    assert foundation["GITHUB_SUBJECT"] == "repo:octo@1/app@2:environment:dev"
    assert foundation["LOCATION"] == "westeurope"
    for name in ("backend", "frontend"):
        assert (tmp_path / name).read_text() == (
            f'# Telemetry\nAPPLICATIONINSIGHTS_CONNECTION_STRING="{TELEMETRY}"\n'
            f'OTEL_SERVICE_NAMESPACE="{setup.PREFIX}"\nPORT="1"\n'
        )
    assert setup.read_env(tmp_path / "azure-mcp") == {
        "AZURE_TENANT_ID": "the-tenant",
        "AZURE_CLIENT_ID": "mcp-id",
        "AZURE_CLIENT_SECRET": MCP_SECRET,
        "AZURE_SUBSCRIPTION_ID": "the-subscription",
    }


def test_setup_turns_deployments_on_after_everything_they_need(cloud: Cloud) -> None:
    setup.setup()

    switched_on = cloud.position("gh variable set AZURE_CLIENT_ID")
    assert cloud.calls[switched_on][1] == "github-id"
    assert switched_on > cloud.position("az deployment group")
    assert switched_on > cloud.position("gh secret set AZURE_SUBSCRIPTION_ID")
    assert cloud.find("gh api --method POST")[0][0].count("name=master") == 1


def test_mcp_identity_can_only_read(cloud: Cloud) -> None:
    setup.setup()

    roles = [line.split("--role ")[1] for line, _, _ in cloud.find("az role")]
    assert len(roles) == 3
    assert all("Reader" in role.split(" --scope /rg")[0] for role in roles)


def test_mcp_secret_is_kept_until_renewed(
    cloud: Cloud, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    present = 'AZURE_CLIENT_ID="mcp-id"\nAZURE_CLIENT_SECRET="present"\n'
    (tmp_path / "azure-mcp").write_text(present)

    setup.connect_mcp(ACCOUNT)
    assert setup.read_env(tmp_path / "azure-mcp")["AZURE_CLIENT_SECRET"] == "present"

    monkeypatch.setenv("RENEW_MCP_SECRET", "1")
    setup.connect_mcp(ACCOUNT)
    assert setup.read_env(tmp_path / "azure-mcp")["AZURE_CLIENT_SECRET"] == MCP_SECRET


def test_no_secret_is_printed(cloud: Cloud, capsys: pytest.CaptureFixture[str]) -> None:
    setup.setup()

    assert MCP_SECRET not in capsys.readouterr().out
    assert MCP_SECRET not in "".join(line for line, _, _ in cloud.calls)


@pytest.mark.parametrize("tenant", ["", "my-tenant"])
def test_azure_sign_in_does_not_use_a_device_code(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, tenant: str
) -> None:
    cloud.missing.add("az account get-access-token")
    monkeypatch.setenv("TENANT", tenant)
    commands = []
    monkeypatch.setattr(setup, "sign_in", lambda *command: commands.append(command))
    setup.sign_in_to_both()
    expected = ("python3", "/infra/setup/az_login.py")
    assert commands == [(*expected, "--tenant", tenant) if tenant else expected]


def test_nothing_changes_without_a_yes(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("builtins.input", lambda _: "")

    assert setup.main() == 1
    changing = ("create", "set", "register", "POST", "PUT", "reset")
    assert not [line for line, _, _ in cloud.calls if set(changing) & set(line.split())]


def test_a_present_group_decides_the_location(cloud: Cloud) -> None:
    cloud.answers["az group exists"] = True

    setup.setup()

    assert cloud.find("az deployment sub")[0][2]["LOCATION"] == "northeurope"


@pytest.mark.parametrize("tags", [{"project": "other-app"}, {}, None])
def test_another_projects_resource_group_is_refused(
    cloud: Cloud, tags: dict[str, str] | None
) -> None:
    cloud.answers["az group exists"] = True
    cloud.answers["az group show"]["tags"] = tags

    with pytest.raises(setup.SetupError, match="another abbreviation"):
        setup.setup()
    assert not cloud.find("az deployment")


def test_needs_an_admin_of_the_repository(cloud: Cloud) -> None:
    cloud.answers[f"gh api repos/{REPO}"] = {"permissions": {"admin": False}}

    with pytest.raises(setup.SetupError, match="not an admin"):
        setup.setup()


def test_a_github_environment_open_to_every_branch_is_refused(cloud: Cloud) -> None:
    cloud.answers[f"gh api repos/{REPO}/environments/dev"] = {
        "deployment_branch_policy": None
    }

    with pytest.raises(setup.SetupError, match="not limited to master"):
        setup.connect_github(REPO, ACCOUNT, "github-id")
    assert not cloud.find("gh variable set")


def test_write_env_refuses_what_would_break_the_file(tmp_path: Path) -> None:
    path = tmp_path / "file"
    path.write_text("A=1\n")

    with pytest.raises(setup.SetupError):
        setup.write_env(path, {"A": 'x"y'})
    assert path.read_text() == "A=1\n"


def test_a_failed_command_is_reported_by_its_first_words() -> None:
    with pytest.raises(setup.SetupError) as error:
        setup.run(sys.executable, "-c", "raise SystemExit(3)", "x", "y", "hidden")
    assert "hidden" not in str(error.value)


def test_dev_is_the_default_environment() -> None:
    assert setup.RESOURCE_GROUP == f"{setup.PREFIX}-dev"
    assert setup.CLIENT_ID == "AZURE_CLIENT_ID"


def test_another_environment_is_separate_and_leaves_local_files_alone(
    prod: None, cloud: Cloud, tmp_path: Path
) -> None:
    before = {path.name: path.read_text() for path in tmp_path.iterdir()}
    environment = f"gh api repos/{REPO}/environments/prod"
    cloud.answers |= {
        environment: LIMITED,
        f"{environment}/deployment": {"branch_policies": []},
    }

    setup.setup()

    foundation = cloud.find("az deployment sub")[0][2]
    assert foundation["ENVIRONMENT"] == "prod"
    assert foundation["GITHUB_SUBJECT"] == "repo:octo@1/app@2:environment:prod"
    group = f"--resource-group {setup.PREFIX}-prod"
    platform = cloud.find("az deployment group")[0][0]
    assert group in platform
    # >>> layer:db
    assert "environmentName=prod" in platform
    # <<< layer:db
    assert cloud.find("gh variable set AZURE_CLIENT_ID_PROD")
    assert all("--env prod" in line for line, _, _ in cloud.find("gh secret set"))
    assert not cloud.find("az ad")
    assert {path.name: path.read_text() for path in tmp_path.iterdir()} == before


@pytest.mark.parametrize("name", ["Prod", "p", "pre-prod", "production"])
def test_an_unusable_environment_name_is_refused(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setattr(setup, "ENVIRONMENT", name)

    with pytest.raises(setup.SetupError, match="ENV must be"):
        setup.setup()
    assert cloud.calls == []
