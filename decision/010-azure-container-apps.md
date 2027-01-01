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
- The frontend is open only to listed IP ranges, and to nobody by default. The
  template has no sign-in, and its README says not to expose an app publicly until
  an auth decision is recorded.
<!-- <<< layer:web -->
<!-- >>> layer:db -->
- **Postgres flexible server** inside the virtual network, with no public
  endpoint, on the smallest size. The apps use its administrator account.
- Migrations run as a Container Apps job between the platform and the apps, so a
  failed migration leaves the running apps alone.
<!-- <<< layer:db -->
- **GHCR** holds the images, and only the newest two of each. They are tagged
  with the commit, never `latest`.
- GitHub signs in to Azure with OpenID Connect; no Azure password is stored.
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
- Production needs its own decision: sign-in, high availability, a database user
  with fewer rights, and replicas that do not scale to zero.
