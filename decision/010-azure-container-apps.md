# ADR-010: Deployment to Azure Container Apps, with images in GHCR

Date: 2027-01-01
Status: Accepted

## Context

The template had no deployment. It needs a cheap development environment that
runs the same images as `compose.yml`, with no second way to configure them.

## Decision

- **Azure Container Apps** on the Consumption plan, in our own virtual network,
  written in Bicep in `infra/`.
<!-- >>> layer:api -->
- The backend has internal ingress only. The browser reaches it through the
  frontend's `/api` proxy, as it does locally.
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- The frontend is open to everyone by default, and can be limited to IP ranges
  (`ALLOWED_IP_RANGES`). Changed on 2027-01-02 by the owner: these are public apps,
  and a domain name follows. The template still has no sign-in, so whoever finds the
  address can read and write everything the app offers. An app with private data
  needs sign-in, with its own decision record, or a limit.
<!-- <<< layer:web -->
<!-- >>> layer:db -->
- **Postgres flexible server** inside the virtual network, with no public
  endpoint, on the smallest size. The apps use its administrator account.
- Migrations run as a Container Apps job between the platform and the apps, so a
  failed migration leaves the running apps alone.
<!-- <<< layer:db -->
- Azure names start with the project's **abbreviation**, 4 to 6 letters chosen at
  `task init`: a Key Vault name has 24 characters at most, too few for a full project
  name. It is the `OTEL_SERVICE_NAMESPACE` too. A `project` tag has the full name.
- **GHCR** holds the images, and only the newest two of each. They are tagged
  with the commit, never `latest`.
- **Two parts, two identities.** A person runs `task azure:setup`, which creates what
  lasts: network, telemetry, identities and roles, and the database. The pipeline only
  deploys containers, so a merge cannot change the network or the data.
- **Environments** (added on 2027-01-02): `ENV` names one, `dev` by default. Each has its
  own resource group, network, data and identities. Merges deploy to `dev`; a person
  starts every other deployment, which reuses the images `dev` has. Those images are kept
  beyond the newest two for as long as the environment runs them.
- Azure keeps the load balancer and addresses of Container Apps in a second resource group.
  That comes with our own network, which keeps the database private.
- `task azure:teardown` deletes an environment again, and the images with the last one. The
  repository goes only on request (`DELETE_REPO=1`), last, and after typing its name. A
  person runs it, like the setup.
- GitHub signs in to Azure with OpenID Connect, as a managed identity that may deploy
  container apps and jobs. GitHub stores three ids and no password.
<!-- >>> layer:db -->
- The setup generates the database password and keeps it in **Key Vault**. Containers
  get a reference to it, and read it with a managed identity of their own. That
  identity exists before the apps do, so the first start already has access; a
  system-assigned one would not.
<!-- <<< layer:db -->
- The local Azure MCP server has its own read-only app registration. It needs a secret
  on a laptop and its port has no sign-in, so it must not share the identity that can
  deploy.
- `cd` starts after `ci` passes. `task infra:lint` runs in CI, outside
  `task verify`, whose content does not change.

## Consequences

- Whether the server is in a virtual network, and the size of the apps' subnet,
  are hard to change later: plan to recreate the environment instead.
- With two images kept, going back more than one version means building it again.
  Two failed deployments in a row remove the image that is still live
  (`infra/README.md`).
- Migrations run while the old revision still serves, so they must work with the
  code already deployed. `db/CLAUDE.md` already asks for this.
- A change to the network, the database or the roles needs `task azure:setup` again,
  by someone with the Owner role.
- The images must be public. A private repository needs a registry sign-in, which this
  does not have.
- `ENV=prod` gives a larger database with longer backups, and nothing else. Production needs its own decision: sign-in, high availability, a database user
  with fewer rights, and replicas that do not scale to zero.
