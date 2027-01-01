// Values come from the environment, so no secret is written to a file or shown
// on a command line. infra/README.md lists them.
using 'main.bicep'

// >>> layer:db
param dbImage = readEnvironmentVariable('DB_IMAGE')
param postgresPassword = readEnvironmentVariable('POSTGRES_PASSWORD')
param registryUsername = readEnvironmentVariable('GHCR_USERNAME', '')
param registryPassword = readEnvironmentVariable('GHCR_READ_TOKEN', '')
// <<< layer:db
