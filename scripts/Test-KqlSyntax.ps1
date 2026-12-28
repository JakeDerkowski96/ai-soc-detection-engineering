<#
.SYNOPSIS
    Parses every .kql file with Microsoft's Kusto parser and fails on syntax errors.

.DESCRIPTION
    Offline check: no Azure sign-in and no permissions beyond reading the files.
    Syntax only; it has no table schemas, so it cannot catch a misspelt column.

    Adapted from the kql-validate job of noodlemctwoodle/Sentinel-As-Code
    (Apache-2.0, see NOTICE). Changes: reads .kql files and runs as a script.

.PARAMETER KustoDllPath
    Path to Kusto.Language.dll (NuGet package Microsoft.Azure.Kusto.Language).

.PARAMETER Path
    Folders to search. Defaults to detections and lab/comparisons.

.EXAMPLE
    ./scripts/Test-KqlSyntax.ps1 -KustoDllPath ./Kusto.Language.dll -Verbose
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$KustoDllPath,
    [string[]]$Path = @('detections', 'lab/comparisons')
)

$ErrorActionPreference = 'Stop'
Add-Type -Path (Resolve-Path -LiteralPath $KustoDllPath).Path

$files = @(Get-ChildItem -Path $Path -Filter '*.kql' -Recurse -File)
if (-not $files) { throw "No .kql files found under: $($Path -join ', ')" }

$failed = 0
foreach ($file in $files) {
    Write-Verbose "Parsing $($file.FullName)"
    $parsed = [Kusto.Language.KustoCode]::Parse((Get-Content -LiteralPath $file.FullName -Raw))
    $diagnostics = @($parsed.GetSyntaxDiagnostics())
    if ($diagnostics.Count) {
        $failed++
        $relative = [IO.Path]::GetRelativePath((Get-Location).Path, $file.FullName)
        $message = ($diagnostics | ForEach-Object { "offset $($_.Start): $($_.Message)" }) -join '; '
        Write-Output "::error file=$relative::KQL syntax error: $message"
    }
}

Write-Output "Parsed $($files.Count) KQL file(s), $failed with errors."
if ($failed) { exit 1 }
