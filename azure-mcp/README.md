# Azure MCP Server (local, always-on)

Runs `mcr.microsoft.com/azure-sdk/azure-mcp` over HTTP on `http://localhost:8080`
so any MCP-capable editor can query Azure resources. See `../compose.azure-mcp.yml`.

## 1. Service principal

`task azure:setup` does steps 1 and 2 for the app's own resource group
([infra/README.md](../infra/README.md)). By hand, or for a whole subscription:

Create an app registration + client secret in Entra ID, then copy
`.env` to `.env.local` and fill in tenant, client ID and secret.

## 2. RBAC for the service principal

The server is started `--read-only`, so only reader-class roles are needed.
Assign at **subscription** scope unless noted.

| Role | Why |
|---|---|
| `Reader` | Browse every resource type (ARM control plane): resource groups, App Service, Container Apps, Qdrant VMs, etc. |
| `Monitoring Reader` | Read metrics and **App Insights telemetry** (`requests`, `dependencies`, `traces`, `exceptions`) via `monitor resource log query`. |
| `Log Analytics Reader` | Run KQL against Log Analytics workspaces (`monitor workspace log query/search`, table listing). |

Optional, add only if you want those tools to return data:

| Role | Scope | Why |
|---|---|---|
| `Key Vault Secrets User` / `Key Vault Reader` | the vault | list/read secrets or just metadata |
| `Storage Blob Data Reader` | storage account | read blob contents (ARM `Reader` only lists accounts) |
| `Cosmos DB Built-in Data Reader` | Cosmos account (data-plane role) | query documents |
| `Cost Management Reader` | subscription | cost / pricing tools |

Do **not** grant `Contributor`/`Owner`: incoming MCP auth is disabled in the
compose file, so anyone who can reach `127.0.0.1:8080` acts as this SP.

## 3. Run

```bash
docker compose -f compose.azure-mcp.yml up -d
# MCP handshake — should return serverInfo "Azure MCP Server" with an Mcp-Session-Id header
curl -s -X POST http://localhost:8080/ \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"curl","version":"0"}}}'
```

The MCP endpoint is the root URL `http://localhost:8080/` (Streamable HTTP). The
server listens on `localhost:5000` inside the container; the `azure-mcp-relay`
socat sidecar exposes it on the published port — see comments in the compose file.

## 4. Connect an editor

VS Code (`.vscode/mcp.json`) / Cursor (`.cursor/mcp.json`):

```json
{ "servers": { "azure": { "type": "http", "url": "http://localhost:8080" } } }
```

Devin (`~/.config/devin/` or `.devin/config.json`):

```json
{ "mcpServers": { "azure": { "type": "http", "url": "http://localhost:8080" } } }
```
