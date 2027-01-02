// First step of `task azure:setup`: the resource group, who may do what in it,
// and the vault for the database password. main.bicep builds on this.
targetScope = 'subscription'

@description('Start of every resource name. The other Bicep files must get the same value.')
@minLength(3)
@maxLength(40)
param prefix string = 'fullstack'

param location string

@description('Which GitHub workflow runs may sign in, e.g. repo:<owner>/<repo>:environment:dev')
param githubSubject string

// >>> layer:db
@description('Written to the vault when it is not empty. Empty: keep the password that is there.')
@secure()
param newPostgresPassword string = ''
// <<< layer:db

resource group 'Microsoft.Resources/resourceGroups@2024-11-01' = {
  name: '${prefix}-dev'
  location: location
}

module identities 'modules/identities.bicep' = {
  scope: group
  name: 'identities'
  params: {
    location: location
    prefix: prefix
    githubSubject: githubSubject
  }
}

// >>> layer:db
module vault 'modules/vault.bicep' = {
  scope: group
  name: 'vault'
  params: {
    location: location
    readerPrincipalId: identities.outputs.appsPrincipalId
    newPostgresPassword: newPostgresPassword
  }
}
// <<< layer:db

@description('The identity GitHub signs in with.')
output githubClientId string = identities.outputs.githubClientId
