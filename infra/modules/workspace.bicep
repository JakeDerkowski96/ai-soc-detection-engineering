// =============================================================================
// Purpose: Log Analytics workspace (general-purpose; Sentinel is layered on top
//   by sentinel-onboarding.bicep).
// Scope: resource group.
// Required permissions: Contributor on the target resource group.
// Usage: consumed by infra/main.bicep.
// =============================================================================

targetScope = 'resourceGroup'

@description('Workspace name (log-<workload>-<alias>-<env>).')
param name string

param location string

@minValue(30)
@maxValue(730)
param retentionInDays int

param tags object

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionInDays
    features: {
      // Query and ingestion go through Entra ID / RBAC; shared keys stay off.
      disableLocalAuth: true
    }
  }
}

output name string = workspace.name
output id string = workspace.id
output customerId string = workspace.properties.customerId
