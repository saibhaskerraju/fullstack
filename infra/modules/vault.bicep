// The vault for the database password and the connection string made from it.

param location string
param prefix string
param tags object
param readerPrincipalId string
@secure()
param newPostgresPassword string

resource vault 'Microsoft.KeyVault/vaults@2024-11-01' = {
  // Vault names are unique across Azure. The other files build the same name.
  name: '${prefix}-kv-${uniqueString(resourceGroup().id)}'
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    // main.bicep reads the password from here to create the server.
    enabledForTemplateDeployment: true
    softDeleteRetentionInDays: 7
  }

  resource password 'secrets' = if (!empty(newPostgresPassword)) {
    name: 'postgres-password'
    properties: {
      value: newPostgresPassword
    }
  }
}

var readerRole = '4633458b-17de-408a-b874-0445c86b69e6' // Key Vault Secrets User

resource readerAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: vault
  name: guid(vault.id, readerPrincipalId, readerRole)
  properties: {
    principalId: readerPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', readerRole)
  }
}
