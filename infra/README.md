# Azure infrastructure

Bicep for a **development** environment, and for others next to it, such as prod:
Azure Container Apps, with images from GHCR. Why it looks like this:
[ADR-010](../decision/010-azure-container-apps.md).

```
internet ────────────────────────────┐
                                     ▼
 virtual network 10.0.0.0/24
   apps 10.0.0.0/26         Container Apps environment
<!-- >>> layer:web -->
                              frontend   public, or limited to IP ranges
<!-- <<< layer:web -->
<!-- >>> layer:api -->
                              backend    inside the environment only
<!-- <<< layer:api -->
<!-- >>> layer:db -->
                              migrate    Flyway job, run by each deployment
   postgres 10.0.0.64/28    Postgres 18, no public endpoint, port 5432 from apps
<!-- <<< layer:db -->
```

| File | Deploys | Run by |
|---|---|---|
| `foundation.bicep` | Resource group, identities and roles, and the Key Vault if there is a database | You: `task azure:setup` |
| `main.bicep` | Application Insights, Log Analytics, network, Container Apps environment, and Postgres if the app has a database | You: `task azure:setup` |
<!-- >>> layer:db -->
| `migrate.bicep` | The Flyway job | Pipeline |
<!-- <<< layer:db -->
<!-- >>> layer:code -->
| `apps.bicep` | The container apps, after the migrations | Pipeline |
<!-- <<< layer:code -->

**The pipeline deploys containers and nothing else.** After changing
`foundation.bicep`, `main.bicep` or a module, run `task azure:setup` again: merging
alone does not apply the change.

Each environment has one resource group, `flst-<environment>`. Azure adds a second one,
`flst-<environment>-managed`, with the load balancer and public addresses of Container
Apps. They cost money all the time. Azure does not allow them in our own group, and
deletes them with it: never change or delete that group yourself. `NetworkWatcherRG`,
if you see it, is Azure's too, free, and shared by the whole subscription.

Every name starts with `flst`, the project's abbreviation, and every resource has a
`project` tag with its full name. App Insights shows the services as `flst.<name>`,
both in Azure and from your machine.

Apps have 0.25 CPU and 0.5 GiB each and scale to zero, so the first request after
a quiet period is slow.
<!-- >>> layer:db -->
Postgres has 32 GB and no high availability: a `Standard_B1ms` with 7 days of backups in
`dev`, a `Standard_B2s` with 35 days in any other environment. It runs, and costs, all
the time.
<!-- <<< layer:db -->

## Pipeline

`.github/workflows/cd.yml` runs when `ci` passes on `master`, or by hand:

1. Build each image and push it to GHCR, tagged with the commit.
2. Delete all but the newest two images of each package, and those that an environment
   other than `dev` runs.
3. Run the migrations if there are any, deploy the apps, and wait until the new
   revisions are ready. Skipped until the setup below is done.

**Two images is a short history.** Container Apps pulls an image again each time a
container starts. After two deployments in a row fail, the image that is still
live is no longer in GHCR, and the app cannot start again once it has scaled to
zero. Fix the deployment before pushing more commits.

### Other environments, such as prod

`dev` is the default everywhere. To add one, a person runs the setup once more:

```bash
task azure:setup ENV=prod
```

`ENV` is 2 to 8 lowercase letters. The environment gets its own resource group, network,
database, Key Vault, identities and GitHub environment; `SUBSCRIPTION` puts it in another
subscription. Your `.env.local` files and the local Azure MCP server stay with `dev`.

Merges deploy to `dev` only. To deploy to another one, run the `cd` workflow in GitHub with
its name as the environment. That builds nothing: it deploys the images of the newest
commit on `master`, which `dev` already has, after running the migrations there.

Only the database is larger there; the apps still scale to zero. Before an environment
holds real users' data, decide on what [ADR-010](../decision/010-azure-container-apps.md) lists for production.

## Setup (once for each environment)

A person runs this, not an agent: it signs in as you, and it creates resources that
cost money. You need:

- the Owner role on the subscription
- the right to create app registrations in Entra ID, for the last step only
- admin rights on the GitHub repository

```bash
task azure:setup
```

It runs `az` and `gh` in a container. For Azure, open the link it prints in a browser
on the same computer; port 8400 must be free, because the answer comes back there. For
GitHub, enter the code it shows. If Azure finds no subscription, pass your directory:
`task azure:setup TENANT=<tenant id>`.
It then shows the subscription, resource group and repository, and changes nothing
until you type `yes`. It stops if `flst-dev` belongs to another project. Options go after the task's name, e.g. `LOCATION=northeurope`:

| Option | Meaning |
|---|---|
| `ENV` | The environment, `dev` by default |
| `LOCATION` | Azure region, `westeurope` by default. Only counts the first time |
| `SUBSCRIPTION`, `TENANT` | Which ones, if your account has several |
<!-- >>> layer:web -->
| `ALLOWED_IP_RANGES` | Who may open the frontend: `203.0.113.4,198.51.100.0/24`, or `0.0.0.0/0` for everyone. Missing: as it is now, and everyone the first time |
<!-- <<< layer:web -->
| `RENEW_MCP_SECRET=1` | Make a new secret for the local Azure MCP server |
| `REPO` | `<owner>/<name>`, if the `origin` remote is not it |

It is safe to run again, for example after a failure.
<!-- >>> layer:web -->
New IP ranges reach the frontend with the next run of the `cd` workflow.
<!-- <<< layer:web -->

Then merge to `master`, or run the `cd` workflow. `task azure:logout` deletes both
sign-ins, which are otherwise kept in a Docker volume on your machine.

### Who can do what

| Identity | Signs in with | May |
|---|---|---|
| `flst-github` | OpenID Connect, only from this repository's GitHub environment of the same name | Deploy container apps and jobs, read the rest of the resource group |
<!-- >>> layer:db -->
| `flst-apps` | Attached to the containers that use the database | Read the secrets in the Key Vault |
<!-- <<< layer:db -->
| `flst-dev-mcp`, for `dev` only | A secret in your `azure-mcp/.env.local`, valid for a year | Read the resource group and its telemetry |

<!-- >>> layer:db -->
The GitHub identity has no role on the Key Vault. It does choose which image runs with
the `flst-apps` identity, so whoever can change `master` can still reach the
database: protect that branch.

<!-- <<< layer:db -->
### What is stored where

| Where | What |
|---|---|
| GitHub | `AZURE_CLIENT_ID` (repository variable; turns deployments on; `AZURE_CLIENT_ID_PROD` for `prod`), `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` (secrets of the GitHub environment, to keep them out of public logs). None of them is a password |
<!-- >>> layer:db -->
| Key Vault | The generated Postgres password, and the connection string made from it. Nobody has to see them |
<!-- <<< layer:db -->
<!-- >>> layer:web -->
| A tag on the Container Apps environment | The allowed IP ranges |
<!-- <<< layer:web -->
| `azure-mcp/.env.local` | The MCP server's identity and secret |
<!-- >>> layer:code -->
| The apps' `.env.local` files | The Application Insights connection string. Local runs, `task e2e` included, then send telemetry too; empty it to stop that |
<!-- <<< layer:code -->

Azure pulls the images without signing in, so the GHCR packages must be public. They
take the visibility of the repository.

## When something fails

`task infra:lint` compiles and lints the Bicep files without signing in to Azure.

If the pipeline cannot sign in to Azure, the error shows the subject that GitHub sent.
Pass it to `task azure:setup` as `GITHUB_SUBJECT`.

The commands below need the Azure CLI, or the Azure portal's Cloud Shell. Container
logs reach Log Analytics after a few minutes:

```bash
az monitor log-analytics query --workspace "$(az monitor log-analytics workspace show --resource-group flst-dev --workspace-name flst-logs --query customerId --output tsv)" --analytics-query "ContainerAppConsoleLogs_CL | order by TimeGenerated desc | take 100 | project TimeGenerated, ContainerName_s, Log_s" --output table
```

## Delete everything

```bash
task azure:teardown
```

This deletes `dev`; `ENV=prod` deletes that one instead. The images go with the last
environment, and the last two rows below only with `dev`.

A person runs this. It shows what goes and asks for the name of the resource group,
because nothing can be brought back:

| Deleted | Created by |
|---|---|
| The resource group: apps, network, telemetry and, if there is one, the database with its data | Setup and pipeline |
<!-- >>> layer:db -->
| The Key Vault, which Azure would keep for 7 days | Setup |
<!-- <<< layer:db -->
| The GitHub environment with its secrets, and `AZURE_CLIENT_ID` | Setup |
| The app's images in GHCR. GitHub asks once more for the right to delete them | Pipeline |
| The app registration `flst-dev-mcp` | Setup |
| The Azure values in your `.env.local` files | Setup |

Your sign-ins are forgotten too. The repository and your local containers stay. Run it
before you delete the repository, and again if it stops halfway. Azure keeps the deleted
logs for 14 days, free of charge, and a new setup with the same name gets them back.

For a throwaway app, `task azure:teardown DELETE_REPO=1` can delete the GitHub repository
too. Once everything else is gone, it asks for the repository's full name; any other answer
keeps it. It refuses while another environment exists. Your local folder always stays.
