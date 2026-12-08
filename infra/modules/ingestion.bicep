// =============================================================================
// Purpose: Everything needed to ingest synthetic events into one workspace through
//   the Logs Ingestion API: DCE, sandbox custom tables, DCR, and (optionally) the
//   role assignments the lab principal needs.
// Scope: resource group.
// Required permissions:
//   - Contributor on the resource group (DCE, DCR, tables)
//   - User Access Administrator / RBAC Administrator on the resource group, only
//     when ingestionPrincipalId is set (role assignments)
// Usage: consumed by infra/main.bicep.
// Notes: Table shapes are loaded from lab/tables/*.json so the generator and the
//   deployed schema share one source of truth. Add a table by adding a JSON file
//   and appending it to tableDefs below.
// =============================================================================

targetScope = 'resourceGroup'

param workspaceName string
param dceName string
param dcrName string
param location string

@minValue(30)
@maxValue(730)
param retentionInDays int

@description('Object ID of the principal that uploads events and queries the workspace. Empty skips assignments.')
param ingestionPrincipalId string = ''

param tags object

// Built-in role definition IDs (public, identical in every tenant).
var monitoringMetricsPublisherRoleId = '3913510d-42f4-4e42-8a64-420c390055eb'
var logAnalyticsReaderRoleId = '73c42c96-874c-492b-b04d-ab87d138a893'

var tableDefs = [
  loadJsonContent('../../lab/tables/SigninLogs_CL.json')
  loadJsonContent('../../lab/tables/AuditLogs_CL.json')
]

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

resource dce 'Microsoft.Insights/dataCollectionEndpoints@2023-03-11' = {
  name: dceName
  location: location
  tags: tags
  properties: {
    networkAcls: {
      publicNetworkAccess: 'Enabled'
    }
  }
}

resource tables 'Microsoft.OperationalInsights/workspaces/tables@2022-10-01' = [for t in tableDefs: {
  parent: workspace
  name: t.name
  properties: {
    plan: 'Analytics'
    retentionInDays: retentionInDays
    totalRetentionInDays: retentionInDays
    schema: {
      name: t.name
      columns: t.columns
    }
  }
}]

resource dcr 'Microsoft.Insights/dataCollectionRules@2023-03-11' = {
  name: dcrName
  location: location
  tags: tags
  properties: {
    dataCollectionEndpointId: dce.id
    streamDeclarations: toObject(tableDefs, t => 'Custom-${t.name}', t => {
      columns: t.columns
    })
    destinations: {
      logAnalytics: [
        {
          name: 'labWorkspace'
          workspaceResourceId: workspace.id
        }
      ]
    }
    dataFlows: [for t in tableDefs: {
      streams: ['Custom-${t.name}']
      destinations: ['labWorkspace']
      // Events arrive already shaped; no transformation, so what the generator
      // emits is exactly what is stored.
      transformKql: 'source'
      outputStream: 'Custom-${t.name}'
    }]
  }
  dependsOn: [
    tables
  ]
}

resource publisher 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(ingestionPrincipalId)) {
  name: guid(dcr.id, ingestionPrincipalId, monitoringMetricsPublisherRoleId)
  scope: dcr
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringMetricsPublisherRoleId)
    principalId: ingestionPrincipalId
    principalType: 'ServicePrincipal'
  }
}

resource reader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(ingestionPrincipalId)) {
  name: guid(workspace.id, ingestionPrincipalId, logAnalyticsReaderRoleId)
  scope: workspace
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', logAnalyticsReaderRoleId)
    principalId: ingestionPrincipalId
    principalType: 'ServicePrincipal'
  }
}

output logsIngestionEndpoint string = dce.properties.logsIngestion.endpoint
output dcrImmutableId string = dcr.properties.immutableId
