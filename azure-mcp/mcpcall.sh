#!/usr/bin/env bash
# Minimal Streamable-HTTP MCP client for smoke tests: mcpcall.sh <tool> '<json-args>'
# Usage: mcpcall.sh tools/list | mcpcall.sh <toolName> '{"command":"...","parameters":{...}}'
set -euo pipefail
URL=${MCP_URL:-http://localhost:8080/}
H=(-H "Content-Type: application/json" -H "Accept: application/json, text/event-stream")
INIT='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"curl","version":"0"}}}'
SID=$(curl -s -D - -o /dev/null "${H[@]}" -d "$INIT" "$URL" | awk 'tolower($1)=="mcp-session-id:"{print $2}' | tr -d '\r')
curl -s "${H[@]}" -H "Mcp-Session-Id: $SID" -d '{"jsonrpc":"2.0","method":"notifications/initialized"}' "$URL" >/dev/null
if [ "$1" = "tools/list" ]; then
  BODY='{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
else
  BODY=$(printf '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"%s","arguments":%s}}' "$1" "${2:-{\}}")
fi
curl -s "${H[@]}" -H "Mcp-Session-Id: $SID" -d "$BODY" "$URL" | sed -n 's/^data: //p'
