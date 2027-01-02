"""Delete everything `setup.py` and the pipeline created for one environment.

`task azure:teardown` runs this in a container, signed in as you. Safe to run again:
it deletes what is still there. The GitHub repository and the code stay.
"""

import os
import re
import sys

import setup
from setup import PROJECT, RESOURCE_GROUP, SetupError, az, gh_api, say

PACKAGES = (
    # >>> layer:db
    f"{PROJECT}-db",
    # <<< layer:db
    # >>> layer:api
    f"{PROJECT}-backend",
    # <<< layer:api
    # >>> layer:web
    f"{PROJECT}-frontend",
    # <<< layer:web
)
PACKAGE_SCOPES = ("read:packages", "delete:packages")
# What setup.py wrote into each .env.local file.
WRITTEN = {
    "backend": ("APPLICATIONINSIGHTS_CONNECTION_STRING",),
    "frontend": ("APPLICATIONINSIGHTS_CONNECTION_STRING",),
    "azure-mcp": (
        "AZURE_TENANT_ID",
        "AZURE_CLIENT_ID",
        "AZURE_CLIENT_SECRET",
        "AZURE_SUBSCRIPTION_ID",
    ),
}


def allow_deleting_packages() -> None:
    """Ask GitHub for the right to delete images, which a sign-in does not include."""
    answer = setup.run("gh", "api", "--include", "user")
    found = re.search("x-oauth-scopes:(.*)", answer, re.IGNORECASE)
    scopes = found[1] if found else ""
    if not all(scope in scopes for scope in PACKAGE_SCOPES):
        say("Allow deleting the images in GHCR")
        setup.sign_in(
            *("gh", "auth", "refresh", "--hostname", "github.com"),
            *("--scopes", ",".join(PACKAGE_SCOPES), "--insecure-storage"),
        )


def connected_environments(repo: str) -> list[str]:
    """The repository variables that let cd.yml deploy, one for each environment."""
    found = gh_api(f"repos/{repo}/actions/variables?per_page=30")["variables"]
    names = [item["name"] for item in found]
    return [name for name in names if name.startswith("AZURE_CLIENT_ID")]


def confirm(account: dict, repo: str, group: dict | None, last: bool) -> None:
    """Show what is about to go, and ask for the name: this cannot be undone."""
    found = "" if group else " (not found in this subscription)"
    local = (
        f"\n- Entra app registration {setup.MCP_APP}"
        "\n- The Azure values in your .env.local files"
    )
    images = ", ".join(PACKAGES)
    print(
        f"\nSubscription:   {account['name']} ({account['id']})"
        f"\nSigned in as:   {account['user']['name']}"
        f"\n\nThis deletes, for good:"
        f"\n- Azure resource group {RESOURCE_GROUP}{found}: everything in it, "
        "with all its data"
        f"\n- GitHub {repo}: environment {setup.ENVIRONMENT} with its secrets, "
        f"and the variable {setup.CLIENT_ID}"
        f"{local if setup.IS_DEV else ''}"
        f"{f'\n- GHCR images: {images}' if last else ''}"
        "\n\nThe GitHub repository and your code stay."
        f"{'' if last else ' So do the images: another environment uses them.'}"
    )
    if input(f"Type {RESOURCE_GROUP} to go on: ").strip() != RESOURCE_GROUP:
        raise SetupError("nothing was deleted")


def stop_deployments(repo: str) -> None:
    """Without its variable, cd.yml no longer deploys to the environment."""
    path = f"repos/{repo}/actions/variables/{setup.CLIENT_ID}"
    setup.run("gh", "api", "--method", "DELETE", path)


def delete_mcp_application(group: dict | None) -> None:
    """Delete the MCP server's identity, which lives outside the resource group.

    Its name alone does not prove that it is this app's: without the resource group,
    it has to be the one in azure-mcp/.env.local.
    """
    own = setup.read_env(setup.ENV_FILES / "azure-mcp").get("AZURE_CLIENT_ID")
    name = f"displayName eq '{setup.MCP_APP}'"
    for app in az("ad", "app", "list", "--filter", name):
        if group or app["appId"] == own:
            az("ad", "app", "delete", "--id", app["appId"])
        else:
            print(f"    Kept {app['appId']}: not the one in azure-mcp/.env.local")


def delete_azure(group: dict | None) -> None:
    """Delete the resource group, and what Azure keeps after that."""
    if group:
        az("group", "delete", "--name", RESOURCE_GROUP, "--yes")
    # >>> layer:db
    # Azure keeps a deleted vault, and its name, for 7 days.
    for vault in az("keyvault", "list-deleted", "--resource-type", "vault"):
        place = vault["properties"]
        if f"/resourcegroups/{RESOURCE_GROUP}/" in place["vaultId"].lower():
            az(
                *("keyvault", "purge", "--name", vault["name"]),
                *("--location", place["location"]),
            )
    # <<< layer:db
    # The record of the deployment would tie the next setup to the same region.
    if any(item["name"] == RESOURCE_GROUP for item in az("deployment", "sub", "list")):
        az("deployment", "sub", "delete", "--name", RESOURCE_GROUP)


def delete_github_environment(repo: str) -> None:
    """Delete the environment, with its secrets."""
    environments = gh_api(f"repos/{repo}/environments?per_page=100")["environments"]
    if setup.ENVIRONMENT in [item["name"] for item in environments]:
        path = f"repos/{repo}/environments/{setup.ENVIRONMENT}"
        setup.run("gh", "api", "--method", "DELETE", path)


def delete_images(repo: str) -> None:
    """Delete the images, which all environments share."""
    owner = repo.split("/")[0]
    kind = "orgs" if gh_api(f"users/{owner}")["type"] == "Organization" else "users"
    packages = f"{kind}/{owner}/packages"
    pages = gh_api(
        f"{packages}?package_type=container&per_page=100", "--paginate", "--slurp"
    )
    present = {item["name"] for page in pages for item in page}
    for package in PACKAGES:
        if package in present:
            path = f"{packages}/container/{package}"
            setup.run("gh", "api", "--method", "DELETE", path)


def clear_env_files() -> None:
    """Empty the values that point at what is gone. Every other line stays."""
    for name, keys in WRITTEN.items():
        path = setup.ENV_FILES / name
        if path.exists():
            present = setup.read_env(path)
            setup.write_env(path, {key: "" for key in keys if key in present})


def teardown() -> None:
    """Every step, with all questions first. Deployments stop before anything goes."""
    setup.check_environment()
    repo = setup.repository(os.environ.get("REPO", ""))
    account = setup.sign_in_to_both()
    if not gh_api(f"repos/{repo}").get("permissions", {}).get("admin"):
        raise SetupError(f"your GitHub account is not an admin of {repo}")
    connected = connected_environments(repo)
    last = not set(connected) - {setup.CLIENT_ID}
    if last:
        allow_deleting_packages()
    group = setup.present_group()
    confirm(account, repo, group, last)

    if setup.CLIENT_ID in connected:
        say("Turning deployments off")
        stop_deployments(repo)

    if setup.IS_DEV:
        say("Deleting the identity of the local Azure MCP server")
        delete_mcp_application(group)

    say("Deleting the Azure resources (10 to 20 minutes)")
    delete_azure(group)

    say("Deleting the GitHub environment")
    delete_github_environment(repo)
    if last:
        say("Deleting the images")
        delete_images(repo)

    if setup.IS_DEV:
        say("Clearing the .env.local files")
        clear_env_files()

    say("Done")
    print("The code and the GitHub repository are still there.")


if __name__ == "__main__":
    try:
        teardown()
    except SetupError as error:
        sys.exit(f"\nazure:teardown: {error}")
    except KeyboardInterrupt:
        sys.exit("\nazure:teardown: stopped. Run it again to delete the rest")
