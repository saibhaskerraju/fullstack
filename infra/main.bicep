// Second step of `task azure:setup`: telemetry, network, Container Apps
// environment and Postgres. The pipeline deploys the containers into it
// (migrate.bicep, apps.bicep) and never changes what is here.

@description('The value foundation.bicep was deployed with.')
@minLength(3)
@maxLength(40)
param prefix string = 'fullstack'

param location string = resourceGroup().location

// >>> layer:web
@description('Comma-separated IPv4 CIDR ranges that may open the frontend. Empty: nobody.')
@maxLength(256)
param allowedIpRanges string = ''
// <<< layer:web

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    location: location
    prefix: prefix
  }
}

module network 'modules/network.bicep' = {
  name: 'network'
  params: {
    location: location
    prefix: prefix
  }
}

module environment 'modules/environment.bicep' = {
  name: 'environment'
  params: {
    location: location
    prefix: prefix
    subnetId: network.outputs.appsSubnetId
    logsName: monitoring.outputs.logsName
    // >>> layer:web
    // A tag, because apps.bicep can read it back: it never passes through GitHub.
    tags: { 'allowed-ip-ranges': allowedIpRanges }
    // <<< layer:web
  }
}

// >>> layer:db
resource vault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: 'kv-${uniqueString(resourceGroup().id)}'
}

module postgres 'modules/postgres.bicep' = {
  name: 'postgres'
  params: {
    location: location
    // Server names are unique across Azure. migrate.bicep builds the same name.
    serverName: '${prefix}-pg-${uniqueString(resourceGroup().id)}'
    databaseName: 'app'
    administratorLogin: 'appadmin'
    administratorPassword: vault.getSecret('postgres-password')
    vaultName: vault.name
    subnetId: network.outputs.postgresSubnetId
    privateDnsZoneId: network.outputs.postgresDnsZoneId
  }
}
// <<< layer:db

@description('For local telemetry. The browser receives it too, so it is not a secret.')
output appInsightsConnectionString string = monitoring.outputs.connectionString
