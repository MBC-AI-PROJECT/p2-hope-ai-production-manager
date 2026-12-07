param()

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo '.venv/Scripts/python.exe'
$excludedNames = @('P2_OPERATOR_TOKEN','P2_OPERATOR_PRINCIPAL_ID',
                   'P2_APPROVER_TOKEN','P2_APPROVER_PRINCIPAL_ID',
                   'P2_DEMO_OPERATOR_TOKEN','P2_DEMO_OPERATOR_PRINCIPAL_ID',
                   'P2_DEMO_APPROVER_TOKEN','P2_DEMO_APPROVER_PRINCIPAL_ID')
$names = @('APP_MODE','P2_DB_TARGET','P2_API_DATABASE','P2_DB_PASSWORD','P2_READ_TOKEN',
           'P2_AGENT_TOKEN','P2_AGENT_PRINCIPAL_ID') + $excludedNames
$prior = @{}
foreach ($name in $names) {
    $prior[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}

try {
    $securePassword = Read-Host 'p2_backend password for TEST' -AsSecureString
    $secureReadToken = Read-Host 'TEST read token' -AsSecureString
    $secureAgentToken = Read-Host 'TEST Agent write token' -AsSecureString
    $env:APP_MODE = 'development'
    $env:P2_DB_TARGET = 'local'
    $env:P2_API_DATABASE = 'p2_production_manager_test'
    $env:P2_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $securePassword).Password
    $env:P2_READ_TOKEN = [System.Net.NetworkCredential]::new('', $secureReadToken).Password
    $env:P2_AGENT_TOKEN = [System.Net.NetworkCredential]::new('', $secureAgentToken).Password
    $env:P2_AGENT_PRINCIPAL_ID = 'DEMO-AGENT'

    if ($env:P2_READ_TOKEN.Length -lt 32 -or $env:P2_AGENT_TOKEN.Length -lt 32 -or
        $env:P2_READ_TOKEN -ceq $env:P2_AGENT_TOKEN) {
        throw 'Use two different TEST tokens, each at least 32 characters.'
    }
    if (-not (Test-Path -LiteralPath $python)) { throw 'The project virtual environment is unavailable.' }

    Push-Location -LiteralPath $repo
    try {
        foreach ($name in $excludedNames) {
            if (Test-Path -LiteralPath "Env:$name") {
                Remove-Item -LiteralPath "Env:$name"
            }
        }
        & $python -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
        if ($LASTEXITCODE -ne 0) { throw "Backend exited with code $LASTEXITCODE" }
    } finally {
        Pop-Location
    }
} finally {
    foreach ($name in $names) {
        if ($null -ne $prior[$name]) {
            [Environment]::SetEnvironmentVariable($name, $prior[$name], 'Process')
        } elseif (Test-Path -LiteralPath "Env:$name") {
            Remove-Item -LiteralPath "Env:$name"
        }
    }
    foreach ($item in @($securePassword, $secureReadToken, $secureAgentToken)) {
        if ($null -ne $item) { $item.Dispose() }
    }
    Remove-Variable securePassword, secureReadToken, secureAgentToken -ErrorAction SilentlyContinue
    Remove-Variable prior -ErrorAction SilentlyContinue
}
