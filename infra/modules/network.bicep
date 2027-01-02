// One small virtual network: a subnet for Container Apps, a subnet for Postgres.

param location string
param prefix string
param tags object

var appsSubnetRange = '10.0.0.0/26'
// >>> layer:db
var postgresSubnetRange = '10.0.0.64/28'

// Only the apps reach Postgres. The subnet may also talk to itself, which the
// service needs; anything else in the virtual network is refused.
resource postgresNsg 'Microsoft.Network/networkSecurityGroups@2024-10-01' = {
  name: '${prefix}-postgres-nsg'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'AllowPostgresFromApps'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourceAddressPrefixes: [appsSubnetRange, postgresSubnetRange]
          sourcePortRange: '*'
          destinationAddressPrefix: postgresSubnetRange
          destinationPortRanges: ['5432', '6432']
        }
      }
      {
        name: 'DenyOtherVnetInbound'
        properties: {
          priority: 4096
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourceAddressPrefix: 'VirtualNetwork'
          sourcePortRange: '*'
          destinationAddressPrefix: '*'
          destinationPortRange: '*'
        }
      }
    ]
  }
}
// <<< layer:db

// Subnets are declared inline: as separate resources, a redeploy of the network
// would try to delete them.
resource vnet 'Microsoft.Network/virtualNetworks@2024-10-01' = {
  name: '${prefix}-vnet'
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: ['10.0.0.0/24']
    }
    subnets: [
      {
        // At least /27, and its size cannot change once the environment exists.
        name: 'apps'
        properties: {
          addressPrefix: appsSubnetRange
          delegations: [
            {
              name: 'container-apps'
              properties: {
                serviceName: 'Microsoft.App/environments'
              }
            }
          ]
        }
      }
      // >>> layer:db
      {
        name: 'postgres'
        properties: {
          addressPrefix: postgresSubnetRange
          networkSecurityGroup: {
            id: postgresNsg.id
          }
          delegations: [
            {
              name: 'postgres'
              properties: {
                serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers'
              }
            }
          ]
        }
      }
      // <<< layer:db
    ]
  }
}

// >>> layer:db
resource postgresDnsZone 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: '${prefix}.private.postgres.database.azure.com'
  location: 'global'
  tags: tags

  resource link 'virtualNetworkLinks' = {
    name: '${prefix}-vnet'
    location: 'global'
    properties: {
      registrationEnabled: false
      virtualNetwork: {
        id: vnet.id
      }
    }
  }
}

output postgresSubnetId string = '${vnet.id}/subnets/postgres'
output postgresDnsZoneId string = postgresDnsZone.id
// <<< layer:db
output appsSubnetId string = '${vnet.id}/subnets/apps'
