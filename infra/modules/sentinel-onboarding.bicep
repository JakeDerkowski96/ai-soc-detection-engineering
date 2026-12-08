// =============================================================================
// Purpose: Onboard an existing Log Analytics workspace to Microsoft Sentinel.
// Scope: resource group.
// Required permissions: Microsoft Sentinel Contributor (or Contributor) on the
//   workspace's resource group.
// Usage: consumed by infra/main.bicep.
// Notes: Kept separate from workspace.bicep because the workspace is a general Azure
//   resource while onboarding is Sentinel-specific.
// =============================================================================

targetScope = 'resourceGroup'

param workspaceName string

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

resource onboarding 'Microsoft.SecurityInsights/onboardingStates@2024-03-01' = {
  name: 'default'
  scope: workspace
  properties: {}
}
