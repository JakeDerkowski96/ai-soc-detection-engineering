// Sandbox environment parameters. Contains no identifiers or secrets.
// The principal that runs the lab is read from the environment at deploy time:
//   export LAB_INGEST_PRINCIPAL_ID=<object id of the OIDC app / service principal>
using '../main.bicep'

param workload = 'detlab'
param environment = 'sandbox'
param tenantAliases = [
  'a'
  'b'
]
param retentionInDays = 30
param ingestionPrincipalId = readEnvironmentVariable('LAB_INGEST_PRINCIPAL_ID', '')
