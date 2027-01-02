// Managed identities: no password exists for either of them.

param location string
param prefix string
param tags object
param environmentName string
param githubSubject string

// GitHub's pipeline. It deploys container apps and jobs, and reads the rest of
// the resource group. It has no role on the vault, the network or the database.
resource github 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: '${prefix}-github'
  location: location
  tags: tags

  resource trust 'federatedIdentityCredentials' = {
    name: 'github-${environmentName}'
    properties: {
      issuer: 'https://token.actions.githubusercontent.com'
      subject: githubSubject
      audiences: ['api://AzureADTokenExchange']
    }
  }
}

var githubRoles = [
  'acdd72a7-3385-48ef-bd42-f606fba81ae7' // Reader
  '358470bc-b998-42bd-ab17-a7e34c199c0f' // Container Apps Contributor
  '4e3d2b60-56ae-4dc6-a233-09c8e5a82e68' // Container Apps Jobs Contributor
]

resource githubAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for role in githubRoles: {
    name: guid(resourceGroup().id, github.id, role)
    properties: {
      principalId: github.properties.principalId
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
    }
  }
]

// >>> layer:db
// The containers that need the database. It may only read the vault's secrets.
resource apps 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: '${prefix}-apps'
  location: location
  tags: tags
}

// Managed Identity Operator: lets the pipeline attach `apps` to a container.
var identityOperator = 'f1a07417-d97a-45cb-824c-7a7467783830'

resource githubAttachesApps 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: apps
  name: guid(apps.id, github.id, identityOperator)
  properties: {
    principalId: github.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', identityOperator)
  }
}

output appsPrincipalId string = apps.properties.principalId
// <<< layer:db
output githubClientId string = github.properties.clientId
