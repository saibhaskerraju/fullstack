// First step of `task azure:setup`: the resource group, who may do what in it,
// and the vault for the database password. main.bicep builds on this.
targetScope = 'subscription'

@description('Abbreviation of the project: the start of every resource name. The other Bicep files must get the same value.')
@minLength(4)
@maxLength(6)
param prefix string = 'flst'

@description('The full project name, for the tags.')
param project string = 'fullstack'

@description('dev, or another environment of the same project, such as prod. Each has its own resource group.')
@minLength(2)
@maxLength(8)
param environmentName string = 'dev'

param location string

@description('Which GitHub workflow runs may sign in, e.g. repo:<owner>/<repo>:environment:dev')
param githubSubject string

// >>> layer:db
@description('Written to the vault when it is not empty. Empty: keep the password that is there.')
@secure()
param newPostgresPassword string = ''
// <<< layer:db

var tags = { project: project }

resource group 'Microsoft.Resources/resourceGroups@2024-11-01' = {
  name: '${prefix}-${environmentName}'
  location: location
  tags: tags
}

module identities 'modules/identities.bicep' = {
  scope: group
  name: 'identities'
  params: {
    location: location
    prefix: prefix
    tags: tags
    environmentName: environmentName
    githubSubject: githubSubject
  }
}

// >>> layer:db
module vault 'modules/vault.bicep' = {
  scope: group
  name: 'vault'
  params: {
    location: location
    prefix: prefix
    tags: tags
    readerPrincipalId: identities.outputs.appsPrincipalId
    newPostgresPassword: newPostgresPassword
  }
}
// <<< layer:db

@description('The identity GitHub signs in with.')
output githubClientId string = identities.outputs.githubClientId
