# Azure infrastructure

Bicep for a **development** environment: Azure Container Apps, with images from
GHCR. Why it looks like this: [ADR-010](../decision/010-azure-container-apps.md).

```
internet ── allowed IP ranges only ──┐
                                     ▼
 virtual network 10.0.0.0/24
   apps 10.0.0.0/26         Container Apps environment
<!-- >>> layer:web -->
                              frontend   public to ALLOWED_IP_RANGES
<!-- <<< layer:web -->
<!-- >>> layer:api -->
                              backend    inside the environment only
<!-- <<< layer:api -->
<!-- >>> layer:db -->
                              db-migrate Flyway job, run by each deployment
   postgres 10.0.0.64/28    Postgres 18, no public endpoint, port 5432 from apps
<!-- <<< layer:db -->
```

| File | Deploys |
|---|---|
| `main.bicep` | The platform: network, Container Apps environment, Log Analytics, and the database and its migration job if the app has one |
<!-- >>> layer:code -->
| `apps.bicep` | The container apps, after the migrations |
<!-- <<< layer:code -->
| `*.bicepparam` | Read every value from the environment |

Apps have 0.25 CPU and 0.5 GiB each and scale to zero, so the first request after
a quiet period is slow.
<!-- >>> layer:db -->
Postgres is a `Standard_B1ms` with 32 GB, no high availability and 7 days of
backups. It runs, and costs, all the time.
<!-- <<< layer:db -->

## Pipeline

`.github/workflows/cd.yml` runs when `ci` passes on `master`, or by hand:

1. Build each image and push it to GHCR, tagged with the commit.
2. Delete all but the newest two images of each package.
3. Deploy `main.bicep`, run the migrations if there are any, deploy the apps, and
   wait until the new revisions are ready. Skipped until the setup below is done.

**Two images is a short history.** Container Apps pulls an image again each time a
container starts. After two deployments in a row fail, the image that is still
live is no longer in GHCR, and the app cannot start again once it has scaled to
zero. Fix the deployment before pushing more commits.

## Setup (once)

Needs the Azure CLI and the Owner role on the subscription.

1. Create the resource group and register the services:

   ```bash
   az group create --name fullstack-dev --location westeurope
   ```

   ```bash
   for p in Microsoft.App Microsoft.DBforPostgreSQL Microsoft.Network Microsoft.OperationalInsights; do az provider register --namespace $p --wait; done
   ```

2. Create an identity for GitHub, allowed to change that resource group only:

   ```bash
   APP_ID=$(az ad app create --display-name fullstack-github --query appId --output tsv)
   ```

   ```bash
   az ad sp create --id "$APP_ID"
   ```

   ```bash
   az role assignment create --assignee "$APP_ID" --role Contributor --scope "$(az group show --name fullstack-dev --query id --output tsv)"
   ```

3. Trust the `dev` environment of this repository. GitHub puts numeric ids in the
   subject for repositories created since 15 July 2026; `gh` looks them up:

   ```bash
   SUBJECT=$(gh api 'repos/{owner}/{repo}' --jq '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):environment:dev"')
   ```

   ```bash
   az ad app federated-credential create --id "$APP_ID" --parameters "{\"name\":\"github-dev\",\"issuer\":\"https://token.actions.githubusercontent.com\",\"subject\":\"$SUBJECT\",\"audiences\":[\"api://AzureADTokenExchange\"]}"
   ```

   An older repository uses `repo:<owner>/<repo>:environment:dev`. If the sign-in
   fails, the error shows the subject that GitHub sent.

4. In GitHub, create an environment called `dev`, limit it to `master`, and add:

| Name | Kind | Value |
|---|---|---|
| `AZURE_CLIENT_ID` | **repository** variable | `$APP_ID`. Setting it turns deployments on, so add it last |
| `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | variable | From `az account show` |
| `AZURE_RESOURCE_GROUP` | variable | `fullstack-dev` |
<!-- >>> layer:web -->
| `ALLOWED_IP_RANGES` | variable | Who may open the frontend: `203.0.113.4/32,198.51.100.0/24`. Empty: nobody |
<!-- <<< layer:web -->
<!-- >>> layer:db -->
| `POSTGRES_PASSWORD` | secret | 12 to 128 characters, with three of: lower case, upper case, digits, symbols |
<!-- <<< layer:db -->
| `GHCR_READ_TOKEN` | secret, optional | Only for private packages: a classic token with `read:packages`, from the repository's owner |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | secret, optional | Turns telemetry on |

5. Run the `cd` workflow. Packages take the visibility of the repository. If Azure
   cannot pull an image, check that first.

## When something fails

`task infra:lint` compiles and lints the Bicep files without signing in to Azure.

Container logs reach Log Analytics after a few minutes:

```bash
az monitor log-analytics query --workspace "$(az monitor log-analytics workspace show --resource-group fullstack-dev --workspace-name fullstack-logs --query customerId --output tsv)" --analytics-query "ContainerAppConsoleLogs_CL | order by TimeGenerated desc | take 100 | project TimeGenerated, ContainerName_s, Log_s" --output table
```

To remove everything, including the data:

```bash
az group delete --name fullstack-dev
```
