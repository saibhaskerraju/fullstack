// Flyway as a one-shot job. The pipeline starts it and waits for it before it
// deploys the apps, as compose.yml does locally.

param location string
param environmentId string
param image string
param databaseHost string
param databaseName string
param databaseUser string
@secure()
param databasePassword string
param registryUsername string
@secure()
param registryPassword string

var privateRegistry = !empty(registryPassword)

resource job 'Microsoft.App/jobs@2025-07-01' = {
  name: 'db-migrate'
  location: location
  properties: {
    environmentId: environmentId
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
      secrets: concat(
        [{ name: 'database-password', value: databasePassword }],
        privateRegistry ? [{ name: 'registry-password', value: registryPassword }] : []
      )
      registries: privateRegistry
        ? [{ server: 'ghcr.io', username: registryUsername, passwordSecretRef: 'registry-password' }]
        : []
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
            { name: 'FLYWAY_URL', value: 'jdbc:postgresql://${databaseHost}:5432/${databaseName}?sslmode=require' }
            { name: 'FLYWAY_USER', value: databaseUser }
            { name: 'FLYWAY_PASSWORD', secretRef: 'database-password' }
          ]
        }
      ]
    }
  }
}
