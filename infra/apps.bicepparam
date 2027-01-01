// Values come from the environment, so no secret is written to a file or shown
// on a command line. infra/README.md lists them.
using 'apps.bicep'

// >>> layer:api
param backendImage = readEnvironmentVariable('BACKEND_IMAGE')
// <<< layer:api
// >>> layer:web
param frontendImage = readEnvironmentVariable('FRONTEND_IMAGE')
// Comma-separated, e.g. 203.0.113.4/32,198.51.100.0/24
param allowedIpRanges = map(
  filter(split(readEnvironmentVariable('ALLOWED_IP_RANGES', ''), ','), range => !empty(trim(range))),
  range => trim(range)
)
// <<< layer:web
// >>> layer:db
param postgresPassword = readEnvironmentVariable('POSTGRES_PASSWORD')
// <<< layer:db
param registryUsername = readEnvironmentVariable('GHCR_USERNAME', '')
param registryPassword = readEnvironmentVariable('GHCR_READ_TOKEN', '')
param appInsightsConnectionString = readEnvironmentVariable('APPLICATIONINSIGHTS_CONNECTION_STRING', '')
