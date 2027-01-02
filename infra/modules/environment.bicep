// The Container Apps environment (Consumption plan).

param location string
param prefix string
param subnetId string
param logsName string
param tags object

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logsName
}

resource environment 'Microsoft.App/managedEnvironments@2025-07-01' = {
  name: '${prefix}-env'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
    // Azure puts the load balancer and public addresses in a group of its own, and
    // deletes it with the environment. Only its name is ours to choose, once.
    infrastructureResourceGroup: '${resourceGroup().name}-managed'
    vnetConfiguration: {
      infrastructureSubnetId: subnetId
      // The environment can take public traffic; each app decides if it does.
      internal: false
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}
