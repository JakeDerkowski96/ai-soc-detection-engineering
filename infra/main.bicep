// =============================================================================
// Purpose:
//   Sandbox for the detection validation lab: one Log Analytics workspace per
//   simulated tenant alias, each onboarded to Microsoft Sentinel, with a data
//   collection endpoint (DCE), sandbox custom tables, and a data collection rule
//   (DCR) so synthetic events can be ingested through the Logs Ingestion API.
//
// Scope: resource group (targetScope below). The resource group itself is created
//   outside this template, in a subscription dedicated to the lab.
//
// Required permissions (see infra/README.md for the full table):
//   - Contributor on the sandbox resource group (workspaces, DCE, DCR, tables)
//   - User Access Administrator (or RBAC Administrator) on the same resource group
//     ONLY when assignRoles = true, because Contributor cannot create role assignments
//
// Usage:
//   az deployment group what-if --resource-group <rg> \
//     --parameters infra/parameters/sandbox.bicepparam
//   az deployment group create  --resource-group <rg> \
//     --parameters infra/parameters/sandbox.bicepparam
//
// Notes:
//   - Re-running is idempotent. Table schemas come from lab/tables/*.json, the same
//     files the generator validates against, so infra and data cannot drift.
//   - Names follow <abbr>-<workload>-<alias>-<env> (CAF abbreviations). The region
//     token is omitted: the lab is single-region and the resource group carries it.
//   - No identifiers are committed. The principal that runs the lab is supplied at
//     deploy time through an environment variable (see the .bicepparam file).
// =============================================================================

targetScope = 'resourceGroup'

@description('Short workload name used in resource names.')
@minLength(3)
@maxLength(10)
param workload string = 'detlab'

@description('Deployment environment token. The lab is sandbox-only by design.')
@allowed(['sandbox'])
param environment string = 'sandbox'

@description('One simulated tenant per alias; each gets its own workspace. Use short lowercase aliases.')
@minLength(1)
param tenantAliases array = ['a', 'b']

@description('Azure region for all resources.')
param location string = resourceGroup().location

@description('Workspace and table retention in days. Synthetic data should expire quickly.')
@minValue(30)
@maxValue(90)
param retentionInDays int = 30

@description('Object ID of the principal that runs the lab (e.g. the GitHub OIDC app). Empty skips role assignments.')
param ingestionPrincipalId string = ''

@description('Additional tags merged over the defaults.')
param extraTags object = {}

var tags = union({
  workload: 'detection-lab'
  environment: environment
  dataClassification: 'synthetic-only'
  managedBy: 'bicep'
}, extraTags)

module workspace 'modules/workspace.bicep' = [for alias in tenantAliases: {
  name: 'ws-${alias}'
  params: {
    name: 'log-${workload}-${alias}-${environment}'
    location: location
    retentionInDays: retentionInDays
    tags: tags
  }
}]

// Sentinel onboarding is layered on the general-purpose workspace module.
module onboarding 'modules/sentinel-onboarding.bicep' = [for (alias, i) in tenantAliases: {
  name: 'sentinel-${alias}'
  params: {
    workspaceName: workspace[i].outputs.name
  }
}]

module ingestion 'modules/ingestion.bicep' = [for (alias, i) in tenantAliases: {
  name: 'ingest-${alias}'
  params: {
    workspaceName: workspace[i].outputs.name
    dceName: 'dce-${workload}-${alias}-${environment}'
    dcrName: 'dcr-${workload}-${alias}-${environment}'
    location: location
    retentionInDays: retentionInDays
    ingestionPrincipalId: ingestionPrincipalId
    tags: tags
  }
}]

// Outputs are environment identifiers. They are consumed by the operator (and set as
// GitHub environment variables); they are never committed and the deploy workflow
// does not print them.
output labs array = [for (alias, i) in tenantAliases: {
  alias: alias
  workspaceId: workspace[i].outputs.customerId
  logsIngestionEndpoint: ingestion[i].outputs.logsIngestionEndpoint
  dcrImmutableId: ingestion[i].outputs.dcrImmutableId
}]
