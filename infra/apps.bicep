// The apps, deployed by the pipeline after the migrations.

@description('The value main.bicep was deployed with.')
@minLength(4)
@maxLength(6)
param prefix string = 'flst'

@description('The full project name, for the tags.')
param project string = 'fullstack'

param location string = resourceGroup().location

// >>> layer:api
param backendImage string
// <<< layer:api
// >>> layer:web
param frontendImage string
// <<< layer:web

@description('Which environment telemetry says it comes from.')
param envMode string = 'dev'

resource environment 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: '${prefix}-env'
}

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: '${prefix}-insights'
}

// Nothing runs, or costs, while nobody uses it. One replica at most: a backend
// replica opens up to 15 connections, and a B1ms server accepts 35.
var scale = { minReplicas: 0, maxReplicas: 1 }
var resources = { cpu: json('0.25'), memory: '0.5Gi' }
var commonEnv = [
  { name: 'ENV_MODE', value: envMode }
  { name: 'LOG_LEVEL', value: 'INFO' }
  { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
  { name: 'OTEL_SERVICE_NAMESPACE', value: prefix }
]

// >>> layer:api
// >>> layer:db
resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: '${prefix}-apps'
}

var vaultUrl = 'https://${prefix}-kv-${uniqueString(resourceGroup().id)}${az.environment().suffixes.keyvaultDns}'
// <<< layer:db

resource backend 'Microsoft.App/containerApps@2025-07-01' = {
  name: '${prefix}-backend'
  location: location
  tags: { project: project }
  // >>> layer:db
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  // <<< layer:db
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        // The browser reaches the API only through the frontend's /api proxy.
        external: false
        targetPort: 8000
      }
      // >>> layer:db
      // A reference: Container Apps fetches the value, this deployment never has it.
      secrets: [
        {
          name: 'database-url'
          keyVaultUrl: '${vaultUrl}/secrets/database-url'
          identity: identity.id
        }
      ]
      // <<< layer:db
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: backendImage
          resources: resources
          env: concat(commonEnv, [
            // >>> layer:db
            { name: 'DATABASE_URL', secretRef: 'database-url' }
            // <<< layer:db
            { name: 'HOST', value: '0.0.0.0' }
            { name: 'PORT', value: '8000' }
            { name: 'OTEL_SERVICE_NAME', value: 'backend' }
          ])
          probes: [
            {
              type: 'Liveness'
              httpGet: { path: '/api/health', port: 8000 }
            }
            // >>> layer:db
            {
              type: 'Readiness'
              httpGet: { path: '/api/health/db', port: 8000 }
              timeoutSeconds: 5
            }
            // <<< layer:db
          ]
        }
      ]
      scale: scale
    }
  }
}
// <<< layer:api

// >>> layer:web
// Written by `task azure:setup`, comma-separated. Missing or empty: nobody.
var allowedIpRanges = filter(
  split(environment.?tags[?'allowed-ip-ranges'] ?? '', ','),
  range => !empty(range)
)

resource frontend 'Microsoft.App/containerApps@2025-07-01' = {
  name: '${prefix}-frontend'
  location: location
  tags: { project: project }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        // The app has no sign-in, so it is public only to the listed ranges.
        external: !empty(allowedIpRanges)
        targetPort: 3000
        // map() and not a `for` loop, whose length must be known in advance.
        ipSecurityRestrictions: map(allowedIpRanges, (range, i) => {
          name: 'allow-${i}'
          action: 'Allow'
          ipAddressRange: range
        })
      }
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: frontendImage
          resources: resources
          env: concat(commonEnv, [
            // >>> layer:api
            { name: 'BACKEND_BASEURL', value: 'https://${backend.properties.configuration.ingress.fqdn}' }
            // <<< layer:api
            { name: 'OTEL_SERVICE_NAME', value: 'frontend' }
          ])
        }
      ]
      scale: scale
    }
  }
}

output frontendUrl string = 'https://${frontend.properties.configuration.ingress.fqdn}'
// <<< layer:web
