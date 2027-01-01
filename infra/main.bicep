// The platform: network, Container Apps environment, Postgres and the migration
// job. The apps are in apps.bicep, so the pipeline can migrate in between.

@description('Start of every resource name. apps.bicep must get the same value.')
@minLength(3)
@maxLength(40)
param prefix string = 'fullstack'

param location string = resourceGroup().location

// >>> layer:db
@description('Flyway image, e.g. ghcr.io/<owner>/fullstack-db:<sha>')
param dbImage string

@secure()
@minLength(12)
param postgresPassword string

@description('Only needed while the GHCR packages are private.')
param registryUsername string = ''

@description('Token with read:packages. Empty: pull without signing in.')
@secure()
param registryPassword string = ''
// <<< layer:db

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
  }
}

// >>> layer:db
module postgres 'modules/postgres.bicep' = {
  name: 'postgres'
  params: {
    location: location
    // Server names are unique across Azure. apps.bicep builds the same name.
    serverName: '${prefix}-pg-${uniqueString(resourceGroup().id)}'
    databaseName: 'app'
    administratorLogin: 'appadmin'
    administratorPassword: postgresPassword
    subnetId: network.outputs.postgresSubnetId
    privateDnsZoneId: network.outputs.postgresDnsZoneId
  }
}

module migrateJob 'modules/migrate-job.bicep' = {
  name: 'migrate-job'
  params: {
    location: location
    environmentId: environment.outputs.id
    image: dbImage
    databaseHost: postgres.outputs.host
    databaseName: 'app'
    databaseUser: 'appadmin'
    databasePassword: postgresPassword
    registryUsername: registryUsername
    registryPassword: registryPassword
  }
}
// <<< layer:db
