# Provide this checkout's official, local TEST launcher with its three private inputs.
$ErrorActionPreference = 'Stop'
try {
    $privateInputs = [Console]::In.ReadLine() | ConvertFrom-Json
} catch {
    throw 'Invalid private TEST input.'
}

# Scoped to this PowerShell process. All authentication, token validation,
# principal selection, and server startup remain in scripts/run_test_backend.ps1.
function Read-Host {
    param([Parameter(Position=0)][string]$Prompt, [switch]$AsSecureString)
    if (!$AsSecureString) { throw 'Unexpected TEST launcher prompt.' }
    $value = switch -CaseSensitive -Exact ($Prompt) {
        'p2_backend password for TEST' { $privateInputs.password }
        'TEST read token'              { $privateInputs.read }
        'TEST Agent write token'       { $privateInputs.write }
        default { throw 'Unexpected TEST launcher prompt.' }
    }
    if ($value -isnot [string] -or $value.Length -eq 0) { throw 'Missing private TEST input.' }
    ConvertTo-SecureString -String $value -AsPlainText -Force
}

& '.\scripts\run_test_backend.ps1'
