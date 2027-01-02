"""Tests for teardown.py. Azure and GitHub are replaced: nothing is deleted."""

from pathlib import Path

import pytest
import setup
import teardown
from test_setup import ACCOUNT, REPO, Cloud

OWN_APP = "own-app"
DELETE = "gh api --method DELETE"
VARIABLE = f"{DELETE} repos/{REPO}/actions/variables/AZURE_CLIENT_ID"
ENVIRONMENT = f"{DELETE} repos/{REPO}/environments/dev"


def _vault(name: str, group: str) -> dict:
    place = {"vaultId": f"/subscriptions/1/resourceGroups/{group}/x", "location": "uae"}
    return {"name": name, "properties": place}


def _pages(*names: str) -> list[list[dict]]:
    return [[{"name": name}] for name in names]


@pytest.fixture
def cloud(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Cloud:
    fake = Cloud()
    fake.answers |= {
        "az group exists": True,
        "az ad app list": [{"appId": OWN_APP}],
        "az keyvault list-deleted": [
            _vault("own-kv", setup.RESOURCE_GROUP),
            _vault("other-kv", f"{setup.RESOURCE_GROUP}-other"),
        ],
        "az deployment sub list": [{"name": setup.RESOURCE_GROUP}, {"name": "other"}],
        "gh api --include user": "X-Oauth-Scopes: delete:packages, read:packages",
        f"gh api repos/{REPO}/actions/variables": {
            "variables": [{"name": "AZURE_CLIENT_ID"}, {"name": "OTHER"}]
        },
        f"gh api repos/{REPO}/environments": {"environments": [{"name": "dev"}]},
        "gh api users/octo": {"type": "User"},
        "gh api users/octo/packages?": _pages("other-app", *teardown.PACKAGES),
    }
    monkeypatch.setattr(setup, "run", fake.run)
    monkeypatch.setattr(setup, "succeeds", fake.succeeds)
    monkeypatch.setattr(setup, "ENV_FILES", tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: setup.RESOURCE_GROUP)
    for name in ("TENANT", "SUBSCRIPTION", "DELETE_REPO"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("REPO", REPO)
    for name in ("backend", "frontend"):
        (tmp_path / name).write_text(
            'PORT="1"\nAPPLICATIONINSIGHTS_CONNECTION_STRING="old"\n'
        )
    (tmp_path / "azure-mcp").write_text(
        f'AZURE_CLIENT_ID="{OWN_APP}"\nAZURE_CLIENT_SECRET="old"\nKEEP="1"\n'
    )
    return fake


def _deletions(cloud: Cloud) -> list[str]:
    words = (" delete ", " purge ", "DELETE")
    return [line for line, _, _ in cloud.calls if any(word in line for word in words)]


def test_everything_is_deleted_after_deployments_stop(cloud: Cloud) -> None:
    teardown.teardown()

    lines = _deletions(cloud)
    assert lines[0] == VARIABLE
    assert lines[1:] == [
        f"az ad app delete --id {OWN_APP} --output json",
        f"az group delete --name {setup.RESOURCE_GROUP} --yes --output json",
        # >>> layer:db
        "az keyvault purge --name own-kv --location uae --output json",
        # <<< layer:db
        f"az deployment sub delete --name {setup.RESOURCE_GROUP} --output json",
        ENVIRONMENT,
        *(
            f"{DELETE} users/octo/packages/container/{package}"
            for package in teardown.PACKAGES
        ),
    ]


def test_env_files_lose_only_the_azure_values(cloud: Cloud, tmp_path: Path) -> None:
    teardown.teardown()

    for name in ("backend", "frontend"):
        assert (tmp_path / name).read_text() == (
            'PORT="1"\nAPPLICATIONINSIGHTS_CONNECTION_STRING=""\n'
        )
    assert (tmp_path / "azure-mcp").read_text() == (
        'AZURE_CLIENT_ID=""\nAZURE_CLIENT_SECRET=""\nKEEP="1"\n'
    )


@pytest.mark.parametrize("answer", ["", "yes", "y"])
def test_nothing_is_deleted_without_the_name(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    monkeypatch.setattr("builtins.input", lambda _: answer)
    with pytest.raises(setup.SetupError, match="nothing was deleted"):
        teardown.teardown()
    assert _deletions(cloud) == []


def test_another_projects_resource_group_is_refused(cloud: Cloud) -> None:
    cloud.answers["az group show"] = {"id": "/rg", "tags": {"project": "other"}}
    with pytest.raises(setup.SetupError, match="belongs to other"):
        teardown.teardown()
    assert _deletions(cloud) == []


def test_needs_an_admin_of_the_repository(cloud: Cloud) -> None:
    cloud.answers[f"gh api repos/{REPO}"] = {"permissions": {"admin": False}}
    with pytest.raises(setup.SetupError, match="not an admin"):
        teardown.teardown()
    assert _deletions(cloud) == []


def test_a_second_run_deletes_only_what_is_left(cloud: Cloud) -> None:
    cloud.answers |= {
        "az group exists": False,
        "az ad app list": [],
        "az keyvault list-deleted": [],
        "az deployment sub list": [],
        f"gh api repos/{REPO}/actions/variables": {"variables": []},
        f"gh api repos/{REPO}/environments": {"environments": []},
    }
    last = teardown.PACKAGES[-1]
    cloud.answers["gh api users/octo/packages?"] = _pages(last)

    teardown.teardown()

    assert _deletions(cloud) == [f"{DELETE} users/octo/packages/container/{last}"]


def test_without_the_group_only_the_known_mcp_identity_goes(cloud: Cloud) -> None:
    cloud.answers["az group exists"] = False
    cloud.answers["az ad app list"] = [{"appId": "someone-elses"}, {"appId": OWN_APP}]

    teardown.teardown()

    assert [line for line, _, _ in cloud.find("az ad app delete")] == [
        f"az ad app delete --id {OWN_APP} --output json"
    ]


def test_github_is_asked_for_the_right_to_delete_images(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    cloud.answers["gh api --include user"] = "X-Oauth-Scopes: repo, read:packages"
    commands = []
    monkeypatch.setattr(setup, "sign_in", lambda *command: commands.append(command))

    teardown.teardown()

    assert [command[:3] for command in commands] == [("gh", "auth", "refresh")]


def test_the_summary_names_the_subscription_and_the_data(
    cloud: Cloud, capsys: pytest.CaptureFixture[str]
) -> None:
    teardown.teardown()

    shown = capsys.readouterr().out
    assert ACCOUNT["id"] in shown
    assert "all its data" in shown


def test_one_of_two_environments_goes_without_the_images_and_local_files(
    prod: None, cloud: Cloud, tmp_path: Path
) -> None:
    before = {path.name: path.read_text() for path in tmp_path.iterdir()}
    both = [{"name": "AZURE_CLIENT_ID"}, {"name": "AZURE_CLIENT_ID_PROD"}]
    cloud.answers |= {
        f"gh api repos/{REPO}/actions/variables": {"variables": both},
        f"gh api repos/{REPO}/environments": {
            "environments": [{"name": "dev"}, {"name": "prod"}]
        },
    }

    teardown.teardown()

    lines = _deletions(cloud)
    assert lines[0] == f"{VARIABLE}_PROD"
    assert lines[-1] == f"{DELETE} repos/{REPO}/environments/prod"
    assert f"az group delete --name {setup.PREFIX}-prod --yes --output json" in lines
    assert not [line for line in lines if "packages" in line or "az ad" in line]
    assert {path.name: path.read_text() for path in tmp_path.iterdir()} == before


def test_dev_keeps_the_images_another_environment_uses(
    cloud: Cloud, capsys: pytest.CaptureFixture[str]
) -> None:
    both = [{"name": "AZURE_CLIENT_ID"}, {"name": "AZURE_CLIENT_ID_PROD"}]
    cloud.answers[f"gh api repos/{REPO}/actions/variables"] = {"variables": both}

    teardown.teardown()

    assert not [line for line in _deletions(cloud) if "packages" in line]
    assert "another environment uses them" in capsys.readouterr().out


def _answer(monkeypatch: pytest.MonkeyPatch, *answers: str) -> None:
    given = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _: next(given))


def test_the_repository_goes_last_when_asked_for_and_named(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DELETE_REPO", "1")
    _answer(monkeypatch, setup.RESOURCE_GROUP, REPO)
    commands = []
    monkeypatch.setattr(setup, "sign_in", lambda *command: commands.append(command))

    teardown.teardown()

    lines = _deletions(cloud)
    assert lines[-1] == f"{DELETE} repos/{REPO}"
    assert "packages" in lines[-2]
    assert ["delete_repo" in " ".join(command) for command in commands] == [True]


@pytest.mark.parametrize("answer", ["", "yes", "app", "octo/other"])
def test_the_repository_stays_without_its_full_name(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    monkeypatch.setenv("DELETE_REPO", "1")
    monkeypatch.setattr(setup, "sign_in", lambda *_: None)
    _answer(monkeypatch, setup.RESOURCE_GROUP, answer)

    teardown.teardown()

    assert f"{DELETE} repos/{REPO}" not in _deletions(cloud)


@pytest.mark.parametrize("value", ["", "0", "false"])
def test_the_repository_is_not_asked_about_by_default(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("DELETE_REPO", value)
    _answer(monkeypatch, setup.RESOURCE_GROUP)

    teardown.teardown()

    assert f"{DELETE} repos/{REPO}" not in _deletions(cloud)


def test_the_repository_stays_when_an_earlier_step_fails(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DELETE_REPO", "1")
    monkeypatch.setattr(setup, "sign_in", lambda *_: None)
    _answer(monkeypatch, setup.RESOURCE_GROUP, REPO)

    def fail(_: str) -> None:
        raise setup.SetupError("no images deleted")

    monkeypatch.setattr(teardown, "delete_images", fail)
    with pytest.raises(setup.SetupError, match="no images deleted"):
        teardown.teardown()
    assert f"{DELETE} repos/{REPO}" not in _deletions(cloud)


def test_the_repository_cannot_go_while_another_environment_uses_it(
    cloud: Cloud, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DELETE_REPO", "1")
    both = [{"name": "AZURE_CLIENT_ID"}, {"name": "AZURE_CLIENT_ID_PROD"}]
    cloud.answers[f"gh api repos/{REPO}/actions/variables"] = {"variables": both}

    with pytest.raises(setup.SetupError, match="another environment"):
        teardown.teardown()
    assert _deletions(cloud) == []
