// The apps, deployed after the migrations. Needs main.bicep's resources.

@description('The value main.bicep was deployed with.')
@minLength(3)
@maxLength(40)
param prefix string = 'fullstack'

param location string = resourceGroup().location

// >>> layer:api
param backendImage string
// <<< layer:api
// >>> layer:web
param frontendImage string

@description('IPv4 CIDR ranges that may open the frontend. Empty: nobody outside the environment can.')
param allowedIpRanges string[] = []
// <<< layer:web

// >>> layer:db
@secure()
param postgresPassword string
// <<< layer:db

@description('Only needed while the GHCR packages are private.')
param registryUsername string = ''

@description('Token with read:packages. Empty: pull without signing in.')
@secure()
param registryPassword string = ''

@description('Optional: telemetry stays off while this is empty.')
param appInsightsConnectionString string = ''

@description('Which environment telemetry says it comes from.')
param envMode string = 'dev'

var privateRegistry = !empty(registryPassword)
var registrySecrets = privateRegistry ? [{ name: 'registry-password', value: registryPassword }] : []
var registries = privateRegistry
  ? [{ server: 'ghcr.io', username: registryUsername, passwordSecretRef: 'registry-password' }]
  : []
// Nothing runs, or costs, while nobody uses it. One replica at most: a backend
// replica opens up to 15 connections, and a B1ms server accepts 35.
var scale = { minReplicas: 0, maxReplicas: 1 }
var resources = { cpu: json('0.25'), memory: '0.5Gi' }
var commonEnv = [
  { name: 'ENV_MODE', value: envMode }
  { name: 'LOG_LEVEL', value: 'INFO' }
  { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
  { name: 'OTEL_SERVICE_NAMESPACE', value: 'fullstack' }
]

resource environment 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: '${prefix}-env'
}

// >>> layer:db
resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2025-08-01' existing = {
  name: '${prefix}-pg-${uniqueString(resourceGroup().id)}'
}
// <<< layer:db

// >>> layer:api
resource backend 'Microsoft.App/containerApps@2025-07-01' = {
  name: 'backend'
  location: location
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
      registries: registries
      secrets: concat(
        registrySecrets,
        // >>> layer:db
        [
          {
            name: 'database-url'
            value: 'postgresql+psycopg://appadmin:${uriComponent(postgresPassword)}@${postgres.properties.fullyQualifiedDomainName}:5432/app?sslmode=require'
          }
        ],
        // <<< layer:db
        []
      )
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: backendImage
          resources: resources
          env: concat(
            commonEnv,
            // >>> layer:db
            [{ name: 'DATABASE_URL', secretRef: 'database-url' }],
            // <<< layer:db
            [
              { name: 'HOST', value: '0.0.0.0' }
              { name: 'PORT', value: '8000' }
              { name: 'OTEL_SERVICE_NAME', value: 'backend' }
            ]
          )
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
resource frontend 'Microsoft.App/containerApps@2025-07-01' = {
  name: 'frontend'
  location: location
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        // The app has no sign-in, so it is public only to the listed ranges.
        external: !empty(allowedIpRanges)
        targetPort: 3000
        ipSecurityRestrictions: [
          for (range, i) in allowedIpRanges: {
            name: 'allow-${i}'
            action: 'Allow'
            ipAddressRange: range
          }
        ]
      }
      registries: registries
      secrets: registrySecrets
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
