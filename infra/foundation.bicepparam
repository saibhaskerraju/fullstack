// From the environment, so the password is never written to a file or shown on
// a command line. infra/setup/setup.py sets them.
using 'foundation.bicep'

param environmentName = readEnvironmentVariable('ENVIRONMENT', 'dev')
param location = readEnvironmentVariable('LOCATION')
param githubSubject = readEnvironmentVariable('GITHUB_SUBJECT')
// >>> layer:db
param newPostgresPassword = readEnvironmentVariable('NEW_POSTGRES_PASSWORD', '')
// <<< layer:db
