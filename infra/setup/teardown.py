"""Delete everything `setup.py` and the pipeline created for this app.

`task azure:teardown` runs this in a container, signed in as you. Safe to run again:
it deletes what is still there. The GitHub repository and the code stay.
"""

import os
import re
import sys

import setup
from setup import PREFIX, PROJECT, RESOURCE_GROUP, SetupError, az, gh_api, say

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


def confirm(account: dict, repo: str, group: dict | None) -> None:
    """Show what is about to go, and ask for the name: this cannot be undone."""
    found = "" if group else " (not found in this subscription)"
    print(
        f"\nSubscription:   {account['name']} ({account['id']})"
        f"\nSigned in as:   {account['user']['name']}"
        f"\n\nThis deletes, for good:"
        f"\n- Azure resource group {RESOURCE_GROUP}{found}: everything in it, "
        "with all its data"
        f"\n- Entra app registration {setup.MCP_APP}"
        f"\n- GitHub {repo}: environment {setup.GITHUB_ENVIRONMENT} with its secrets, "
        "and the variable AZURE_CLIENT_ID"
        f"\n- GHCR images: {', '.join(PACKAGES)}"
        "\n- The Azure values in your .env.local files"
        "\n\nThe GitHub repository and your code stay."
    )
    if input(f"Type {RESOURCE_GROUP} to go on: ").strip() != RESOURCE_GROUP:
        raise SetupError("nothing was deleted")


def stop_deployments(repo: str) -> None:
    """Without this variable, cd.yml no longer deploys."""
    path = f"repos/{repo}/actions/variables"
    names = [item["name"] for item in gh_api(f"{path}?per_page=30")["variables"]]
    if "AZURE_CLIENT_ID" in names:
        setup.run("gh", "api", "--method", "DELETE", f"{path}/AZURE_CLIENT_ID")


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
    if any(item["name"] == PREFIX for item in az("deployment", "sub", "list")):
        az("deployment", "sub", "delete", "--name", PREFIX)


def delete_from_github(repo: str) -> None:
    """Delete the environment, with its secrets, and the images."""
    environments = gh_api(f"repos/{repo}/environments?per_page=100")["environments"]
    if setup.GITHUB_ENVIRONMENT in [item["name"] for item in environments]:
        path = f"repos/{repo}/environments/{setup.GITHUB_ENVIRONMENT}"
        setup.run("gh", "api", "--method", "DELETE", path)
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
    repo = setup.repository(os.environ.get("REPO", ""))
    account = setup.sign_in_to_both()
    if not gh_api(f"repos/{repo}").get("permissions", {}).get("admin"):
        raise SetupError(f"your GitHub account is not an admin of {repo}")
    allow_deleting_packages()
    group = setup.present_group()
    confirm(account, repo, group)

    say("Turning deployments off")
    stop_deployments(repo)

    say("Deleting the identity of the local Azure MCP server")
    delete_mcp_application(group)

    say("Deleting the Azure resources (10 to 20 minutes)")
    delete_azure(group)

    say("Deleting the GitHub environment and the images")
    delete_from_github(repo)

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
