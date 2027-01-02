// Flyway as a one-shot job. The pipeline deploys it, starts it and waits for it
// before it deploys the apps, as compose.yml does locally.

@description('The value main.bicep was deployed with.')
@minLength(4)
@maxLength(6)
param prefix string = 'flst'

@description('The full project name, for the tags.')
param project string = 'fullstack'

param location string = resourceGroup().location

@description('e.g. ghcr.io/<owner>/fullstack-db:<sha>')
param image string

resource environment 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: '${prefix}-env'
}

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2025-08-01' existing = {
  name: '${prefix}-pg-${uniqueString(resourceGroup().id)}'
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: '${prefix}-apps'
}

var vaultUrl = 'https://${prefix}-kv-${uniqueString(resourceGroup().id)}${az.environment().suffixes.keyvaultDns}'

resource job 'Microsoft.App/jobs@2025-07-01' = {
  name: '${prefix}-migrate'
  location: location
  tags: { project: project }
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 900
      // A failed migration needs a person, not a second attempt.
      replicaRetryLimit: 0
      manualTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
      }
      secrets: [
        {
          name: 'database-password'
          keyVaultUrl: '${vaultUrl}/secrets/postgres-password'
          identity: identity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'flyway'
          image: image
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'FLYWAY_URL'
              value: 'jdbc:postgresql://${postgres.properties.fullyQualifiedDomainName}:5432/app?sslmode=require'
            }
            { name: 'FLYWAY_USER', value: 'appadmin' }
            { name: 'FLYWAY_PASSWORD', secretRef: 'database-password' }
          ]
        }
      ]
    }
  }
}
