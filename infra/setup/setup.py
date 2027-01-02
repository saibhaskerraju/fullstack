"""Create an Azure environment of the app and connect GitHub to it.

`task azure:setup` runs this in a container, signed in as you. Safe to run again:
it changes what differs and keeps the database password and the MCP secret.

Standard library only. No secret is printed or put on a command line.
"""

# >>> layer:web
import ipaddress

# <<< layer:web
import json
import os
import re

# >>> layer:db
import secrets
import string

# <<< layer:db
import subprocess
import sys
from pathlib import Path

PROJECT = "fullstack"
# The project's abbreviation, which starts every name in Azure.
PREFIX = "flst"
# ENV of the task. It names the resource group and the GitHub environment.
ENVIRONMENT = os.environ.get("ENVIRONMENT") or "dev"
# Merges deploy to this one, and the local .env.local files and MCP server use it.
IS_DEV = ENVIRONMENT == "dev"
RESOURCE_GROUP = f"{PREFIX}-{ENVIRONMENT}"
MCP_APP = f"{PREFIX}-{ENVIRONMENT}-mcp"
# The repository variable that lets cd.yml deploy to this environment.
CLIENT_ID = "AZURE_CLIENT_ID" if IS_DEV else f"AZURE_CLIENT_ID_{ENVIRONMENT.upper()}"
INFRA = Path("/infra")
# The task mounts each .env.local file here, and nothing else from the repo.
ENV_FILES = Path("/env")
PROVIDERS = (
    "Microsoft.App",
    "Microsoft.ContainerService",
    "Microsoft.DBforPostgreSQL",
    "Microsoft.Insights",
    "Microsoft.KeyVault",
    "Microsoft.ManagedIdentity",
    "Microsoft.Network",
    "Microsoft.OperationalInsights",
)
# What azure-mcp/README.md allows: it must never be able to change anything.
MCP_ROLES = ("Reader", "Monitoring Reader", "Log Analytics Reader")


class SetupError(Exception):
    """Something the person running the setup has to fix."""


def run(*command: str, stdin: str | None = None, **env: str) -> str:
    """Run a command and return what it printed; its errors stay on the terminal."""
    result = subprocess.run(
        command,
        input=stdin,
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, **env},
        check=False,
    )
    if result.returncode != 0:
        raise SetupError(f"`{' '.join(command[:4])}` failed; see the error above")
    return result.stdout


def succeeds(*command: str) -> bool:
    """Whether a command works, without showing its output."""
    return subprocess.run(command, capture_output=True, check=False).returncode == 0


def sign_in(*command: str) -> None:
    """Run an interactive sign-in on the terminal."""
    if subprocess.run(command, check=False).returncode != 0:
        raise SetupError("the sign-in did not finish")


def az(*args: str, **env: str) -> dict | list | None:
    """Run az and return its JSON, or None when it prints nothing."""
    out = run("az", *args, "--output", "json", **env)
    return json.loads(out) if out.strip() else None


def gh_api(path: str, *args: str) -> dict:
    """Call the GitHub API."""
    return json.loads(run("gh", "api", path, *args) or "{}")


def say(text: str) -> None:
    print(f"\n==> {text}")


# --- Input -------------------------------------------------------------------


def check_environment() -> None:
    """Refuse a name that Azure, GitHub or the Bicep files cannot use."""
    if not re.fullmatch("[a-z]{2,8}", ENVIRONMENT):
        raise SetupError("ENV must be 2 to 8 lowercase letters, such as dev or prod")


def repository(value: str) -> str:
    """owner/name, from a git remote's URL or from owner/name itself."""
    match = re.search(r"([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", value.strip())
    if not match:
        raise SetupError("cannot tell the GitHub repository. Pass REPO=<owner>/<name>")
    return f"{match[1]}/{match[2]}"


# >>> layer:web
EVERYONE = "0.0.0.0/0"


def ip_ranges(value: str) -> str:
    """The comma-separated ranges, checked. A plain address means just that one."""
    try:
        ranges = [
            str(ipaddress.IPv4Network(part.strip()))
            for part in value.split(",")
            if part.strip()
        ]
    except ValueError as error:
        raise SetupError(f"ALLOWED_IP_RANGES: {error}") from error
    joined = ",".join(ranges)
    if len(joined) > 256:
        raise SetupError("ALLOWED_IP_RANGES: 256 characters at most")
    return joined


def chosen_ip_ranges() -> str:
    """From ALLOWED_IP_RANGES, else what it is now, else everyone."""
    if value := os.environ.get("ALLOWED_IP_RANGES"):
        return ip_ranges(value)
    environments = az(
        "resource",
        "list",
        "--resource-type",
        "Microsoft.App/managedEnvironments",
        "--query",
        f"[?name=='{PREFIX}-env' && resourceGroup=='{RESOURCE_GROUP}']",
    )
    tags = (environments[0].get("tags") if environments else None) or {}
    return ip_ranges(tags.get("allowed-ip-ranges") or EVERYONE)


# <<< layer:web
# >>> layer:db
def new_password() -> str:
    """Long and random, with the lower case, upper case and digits Azure asks for."""
    alphabet = string.ascii_letters + string.digits
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(40))
        if all(re.search(kind, password) for kind in ("[a-z]", "[A-Z]", "[0-9]")):
            return password


def password_to_write(subscription: str, group: dict | None) -> str:
    """A new password when the vault has none yet, else an empty string."""
    if not group:
        return new_password()
    vaults = az("keyvault", "list", "--resource-group", RESOURCE_GROUP)
    if not vaults:
        return new_password()
    # Azure's management API lists names only, which needs no right to read them.
    url = (
        f"https://management.azure.com/subscriptions/{subscription}/resourceGroups/"
        f"{RESOURCE_GROUP}/providers/Microsoft.KeyVault/vaults/{vaults[0]['name']}"
        "/secrets?api-version=2024-11-01"
    )
    names = [
        item["name"] for item in az("rest", "--method", "get", "--url", url)["value"]
    ]
    return "" if "postgres-password" in names else new_password()


# <<< layer:db
def subject(repo: str) -> str:
    """The subject GitHub puts in the sign-in of a job that uses the environment.

    Repositories created since 15 July 2026 have numeric ids in it, so that
    nobody can take over the name. GitHub reports the prefix each one uses.
    """
    claims = gh_api(f"repos/{repo}/actions/oidc/customization/sub")
    prefix = claims.get("sub_claim_prefix", "").rstrip(":")
    if not claims.get("use_default", True) or not prefix:
        raise SetupError(
            f"{repo} has its own OIDC subject format. Reset it to the default, or "
            "pass GITHUB_SUBJECT with the subject its jobs send"
        )
    if not prefix.startswith("repo:"):
        prefix = f"repo:{prefix}"
    return f"{prefix}:environment:{ENVIRONMENT}"


def present_group() -> dict | None:
    """This project's resource group, if it exists. Another project's is refused."""
    if not az("group", "exists", "--name", RESOURCE_GROUP):
        return None
    group = az("group", "show", "--name", RESOURCE_GROUP)
    owner = (group.get("tags") or {}).get("project")
    if owner != PROJECT:
        raise SetupError(
            f"{RESOURCE_GROUP} already exists and belongs to {owner or 'something else'}, "
            f"not to {PROJECT}. Use another subscription, or another abbreviation"
        )
    return group


def confirm(account: dict, repo: str, location: str) -> None:
    """Show what is about to change, and where, before anything does."""
    print(
        f"\nSubscription:   {account['name']} ({account['id']})"
        f"\nSigned in as:   {account['user']['name']}"
        f"\nProject:        {PROJECT}, abbreviated {PREFIX}"
        f"\nResource group: {RESOURCE_GROUP} in {location}"
        f"\nGitHub:         {repo}, environment {ENVIRONMENT}"
        "\n\nThis creates or updates Azure resources that cost money."
    )
    if input("Type yes to go on: ").strip().lower() != "yes":
        raise SetupError("nothing was changed")


# --- Steps -------------------------------------------------------------------


def sign_in_to_both() -> dict:
    """Sign in where needed, and return the Azure account that is active."""
    if not succeeds("az", "account", "get-access-token"):
        say("Sign in to Azure")
        tenant = os.environ.get("TENANT")
        print("    Open the long link below in a browser on this computer.")
        # Not a device code: Entra's security defaults block those.
        sign_in(
            *("python3", str(INFRA / "setup" / "az_login.py")),
            *(("--tenant", tenant) if tenant else ()),
        )
    if subscription := os.environ.get("SUBSCRIPTION"):
        run("az", "account", "set", "--subscription", subscription)
    if not succeeds("gh", "auth", "status", "--hostname", "github.com"):
        say("Sign in to GitHub")
        # "ssh" only keeps gh from setting up git, which is not in the container.
        sign_in(
            *("gh", "auth", "login", "--hostname", "github.com", "--web"),
            *("--git-protocol", "ssh", "--skip-ssh-key", "--insecure-storage"),
        )
    return az("account", "show")


def deploy(scope: str, *args: str, **env: str) -> dict:
    """Deploy a Bicep file and return its outputs."""
    result = az("deployment", scope, "create", "--name", RESOURCE_GROUP, *args, **env)
    outputs = result["properties"].get("outputs") or {}
    return {name: output["value"] for name, output in outputs.items()}


def register_providers() -> None:
    """Turn on the Azure services the Bicep files use."""
    for provider in PROVIDERS:
        print(f"    {provider}")
        run("az", "provider", "register", "--namespace", provider, "--wait")


def connect_github(repo: str, account: dict, client_id: str) -> None:
    """Create the environment and store the three ids. None of them is a password."""
    environment = f"repos/{repo}/environments/{ENVIRONMENT}"
    if not succeeds("gh", "api", environment):
        policy = {"protected_branches": False, "custom_branch_policies": True}
        body = json.dumps({"deployment_branch_policy": policy})
        run("gh", "api", "--method", "PUT", environment, "--input", "-", stdin=body)
    # Only master may deploy. Without this, any branch could sign in to Azure.
    policy = gh_api(environment).get("deployment_branch_policy") or {}
    if not policy.get("custom_branch_policies"):
        raise SetupError(
            f"the GitHub environment {ENVIRONMENT} exists and is not limited to "
            "master. In its settings, choose `Selected branches and tags`"
        )
    policies = gh_api(f"{environment}/deployment-branch-policies")
    names = [policy["name"] for policy in policies.get("branch_policies", [])]
    if "master" not in names:
        run(
            *("gh", "api", "--method", "POST"),
            f"{environment}/deployment-branch-policies",
            *("--field", "name=master", "--field", "type=branch"),
        )
    # Secrets only to keep them out of this repository's logs.
    for name, value in (
        ("AZURE_TENANT_ID", account["tenantId"]),
        ("AZURE_SUBSCRIPTION_ID", account["id"]),
    ):
        run(
            *("gh", "secret", "set", name, "--repo", repo),
            *("--env", ENVIRONMENT),
            stdin=value,
        )
    # Last: cd.yml deploys once this exists. A job's `if` cannot read a secret.
    run("gh", "variable", "set", CLIENT_ID, "--repo", repo, stdin=client_id)


def read_env(path: Path) -> dict[str, str]:
    """The KEY=value lines of an env file."""
    lines = re.findall(r"^(\w+)=(.*)$", path.read_text(encoding="utf-8"), re.MULTILINE)
    return {key: value.strip().strip("\"'") for key, value in lines}


def write_env(path: Path, values: dict[str, str]) -> None:
    """Set some keys of an env file and leave every other line as it is."""
    text = path.read_text(encoding="utf-8")
    for key, value in values.items():
        if re.search(r'["\\$`\s]', value):
            raise SetupError(f"{key} has a character that an env file cannot hold")
        line = f'{key}="{value}"'
        text, found = re.subn(
            rf"^{key}=.*$", lambda _, line=line: line, text, flags=re.MULTILINE
        )
        if not found:
            text = f"{text.rstrip()}\n{line}\n".lstrip()
    # In place: a mounted file cannot be replaced by another one.
    path.write_text(text, encoding="utf-8", newline="\n")


def mcp_application() -> str:
    """The client id of the MCP server's app registration, created if missing."""
    found = az("ad", "app", "list", "--filter", f"displayName eq '{MCP_APP}'")
    if len(found) > 1:
        raise SetupError(f"more than one app registration is called {MCP_APP}")
    app = found[0] if found else az("ad", "app", "create", "--display-name", MCP_APP)
    client_id = app["appId"]
    principals = az("ad", "sp", "list", "--filter", f"appId eq '{client_id}'")
    principal = (
        principals[0] if principals else az("ad", "sp", "create", "--id", client_id)
    )
    group = az("group", "show", "--name", RESOURCE_GROUP)
    for role in MCP_ROLES:
        az(
            *("role", "assignment", "create", "--role", role, "--scope", group["id"]),
            *("--assignee-object-id", principal["id"]),
            *("--assignee-principal-type", "ServicePrincipal"),
        )
    return client_id


def connect_mcp(account: dict) -> None:
    """Give the local Azure MCP server a read-only identity of its own."""
    path = ENV_FILES / "azure-mcp"
    client_id = mcp_application()
    present = read_env(path)
    values = {
        "AZURE_TENANT_ID": account["tenantId"],
        "AZURE_CLIENT_ID": client_id,
        "AZURE_SUBSCRIPTION_ID": account["id"],
    }
    keep = present.get("AZURE_CLIENT_ID") == client_id and present.get(
        "AZURE_CLIENT_SECRET"
    )
    if not keep or os.environ.get("RENEW_MCP_SECRET"):
        # --append: other people's secrets for the same app keep working.
        created = az(
            *("ad", "app", "credential", "reset", "--id", client_id, "--append"),
            *("--display-name", "task azure:setup", "--years", "1"),
        )
        values["AZURE_CLIENT_SECRET"] = created["password"]
    write_env(path, values)


def connect_local(account: dict, connection_string: str) -> None:
    """Point this computer's .env.local files and MCP server at the environment."""
    say("Filling in the .env.local files")
    telemetry = {
        "APPLICATIONINSIGHTS_CONNECTION_STRING": connection_string,
        # App Insights shows each service as <namespace>.<name>, as it does in Azure.
        "OTEL_SERVICE_NAMESPACE": PREFIX,
    }
    for name in ("backend", "frontend"):
        if (path := ENV_FILES / name).exists():
            write_env(path, telemetry)

    # Last: it needs a right in Entra ID that the rest does not.
    say("Creating the read-only identity of the local Azure MCP server")
    connect_mcp(account)


def setup() -> None:
    """Every step, in an order where a failure leaves nothing half connected."""
    check_environment()
    repo = repository(os.environ.get("REPO", ""))
    account = sign_in_to_both()
    if not gh_api(f"repos/{repo}").get("permissions", {}).get("admin"):
        raise SetupError(f"your GitHub account is not an admin of {repo}")
    github_subject = os.environ.get("GITHUB_SUBJECT") or subject(repo)
    group = present_group()
    # A resource group cannot move, so a present one decides.
    location = (
        group["location"] if group else os.environ.get("LOCATION") or "westeurope"
    )
    platform_parameters: list[str] = []
    # >>> layer:db
    platform_parameters.append(f"environmentName={ENVIRONMENT}")
    # <<< layer:db
    # >>> layer:web
    ranges = chosen_ip_ranges()
    platform_parameters.append(f"allowedIpRanges={ranges}")
    print(f"\nFrontend open to: {'everyone' if ranges == EVERYONE else ranges}")
    # <<< layer:web
    confirm(account, repo, location)

    say("Registering the Azure services (a few minutes the first time)")
    register_providers()

    say("Creating the resource group, identities and roles")
    environment = {
        "ENVIRONMENT": ENVIRONMENT,
        "LOCATION": location,
        "GITHUB_SUBJECT": github_subject,
    }
    # >>> layer:db
    environment["NEW_POSTGRES_PASSWORD"] = password_to_write(account["id"], group)
    # <<< layer:db
    foundation = deploy(
        "sub",
        *("--location", location),
        *("--parameters", str(INFRA / "foundation.bicepparam")),
        **environment,
    )

    say("Creating the network, telemetry and apps environment (10 to 20 minutes)")
    platform = deploy(
        "group",
        *("--resource-group", RESOURCE_GROUP),
        *("--template-file", str(INFRA / "main.bicep")),
        *(("--parameters", *platform_parameters) if platform_parameters else ()),
    )

    say("Connecting GitHub")
    connect_github(repo, account, foundation["githubClientId"])

    if IS_DEV:
        connect_local(account, platform["appInsightsConnectionString"])

    say("Done")
    print(
        "The next merge to master deploys the app. To deploy now, run the `cd`\n"
        "workflow in GitHub."
        if IS_DEV
        else "Merges do not deploy here. To deploy what dev runs, run the `cd` workflow\n"
        f"in GitHub with the environment {ENVIRONMENT}."
    )
    print("`task azure:logout` forgets both sign-ins.")


def main() -> int:
    """Command-line entry point."""
    try:
        setup()
    except SetupError as error:
        print(f"\nazure:setup: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nazure:setup: stopped. It is safe to run again.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
