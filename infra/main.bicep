// Second step of `task azure:setup`: telemetry, network, Container Apps
// environment and Postgres. The pipeline deploys the containers into it
// (migrate.bicep, apps.bicep) and never changes what is here.

@description('The value foundation.bicep was deployed with.')
@minLength(4)
@maxLength(6)
param prefix string = 'flst'

@description('The full project name, for the tags.')
param project string = 'fullstack'

param location string = resourceGroup().location

// >>> layer:db
@description('The value foundation.bicep was deployed with.')
param environmentName string = 'dev'
// <<< layer:db

// >>> layer:web
@description('Comma-separated IPv4 CIDR ranges that may open the frontend. 0.0.0.0/0: everyone. Empty: nobody.')
@maxLength(256)
param allowedIpRanges string = ''
// <<< layer:web

var tags = { project: project }

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    location: location
    prefix: prefix
    tags: tags
  }
}

module network 'modules/network.bicep' = {
  name: 'network'
  params: {
    location: location
    prefix: prefix
    tags: tags
  }
}

module environment 'modules/environment.bicep' = {
  name: 'environment'
  params: {
    location: location
    prefix: prefix
    subnetId: network.outputs.appsSubnetId
    logsName: monitoring.outputs.logsName
    tags: {
      ...tags
      // >>> layer:web
      // A tag, because apps.bicep can read it back: it never passes through GitHub.
      'allowed-ip-ranges': allowedIpRanges
      // <<< layer:web
    }
  }
}

// >>> layer:db
// dev is cheap. Any other environment gets twice the memory and the longest backups.
var isDev = environmentName == 'dev'

resource vault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: '${prefix}-kv-${uniqueString(resourceGroup().id)}'
}

module postgres 'modules/postgres.bicep' = {
  name: 'postgres'
  params: {
    location: location
    // Server names are unique across Azure. migrate.bicep builds the same name.
    serverName: '${prefix}-pg-${uniqueString(resourceGroup().id)}'
    size: isDev ? 'Standard_B1ms' : 'Standard_B2s'
    backupDays: isDev ? 7 : 35
    databaseName: 'app'
    administratorLogin: 'appadmin'
    administratorPassword: vault.getSecret('postgres-password')
    vaultName: vault.name
    tags: tags
    subnetId: network.outputs.postgresSubnetId
    privateDnsZoneId: network.outputs.postgresDnsZoneId
  }
}
// <<< layer:db

@description('For local telemetry. The browser receives it too, so it is not a secret.')
output appInsightsConnectionString string = monitoring.outputs.connectionString
