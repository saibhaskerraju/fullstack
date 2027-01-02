// Postgres with development settings: a small burstable size, no high availability,
// local backups, reachable only from the virtual network.

param location string
param tags object
param serverName string
@description('A burstable size. Small ones accept few connections: apps.bicep limits the replicas.')
param size string
param backupDays int
param databaseName string
param administratorLogin string
@secure()
param administratorPassword string
param vaultName string
param subnetId string
param privateDnsZoneId string

resource server 'Microsoft.DBforPostgreSQL/flexibleServers@2025-08-01' = {
  name: serverName
  location: location
  tags: tags
  sku: {
    name: size
    tier: 'Burstable'
  }
  properties: {
    version: '18'
    administratorLogin: administratorLogin
    administratorLoginPassword: administratorPassword
    storage: {
      storageSizeGB: 32
      // Off: storage never shrinks, so a server that grew by itself would make
      // the next deployment fail.
      autoGrow: 'Disabled'
    }
    backup: {
      backupRetentionDays: backupDays
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
    network: {
      delegatedSubnetResourceId: subnetId
      privateDnsZoneArmResourceId: privateDnsZoneId
    }
  }

  resource database 'databases' = {
    name: databaseName
    properties: {
      charset: 'UTF8'
      collation: 'en_US.utf8'
    }
  }
}

resource vault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: vaultName

  // What the backend reads. Only the vault holds it: no output, no GitHub secret.
  resource databaseUrl 'secrets' = {
    name: 'database-url'
    properties: {
      value: 'postgresql+psycopg://${administratorLogin}:${uriComponent(administratorPassword)}@${server.properties.fullyQualifiedDomainName}:5432/${databaseName}?sslmode=require'
    }
  }
}
