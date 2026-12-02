param(
    [switch]$IncludePostgreSQL,
    [string]$OutputDirectory = (Join-Path $env:TEMP 'p2-rag-step49')
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$python = Join-Path $repo '.venv/Scripts/python.exe'
$names = @('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','P2_RUN_RAG_MODEL_TESTS','P2_RUN_DB_TESTS','P2_DB_PASSWORD')
$prior = @{}
foreach ($name in $names) {
    $prior[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}
Push-Location -LiteralPath $repo
try {
    $env:HF_HUB_OFFLINE = '1'
    $env:TRANSFORMERS_OFFLINE = '1'
    $env:P2_RUN_RAG_MODEL_TESTS = '1'
    if ($IncludePostgreSQL) {
        $securePassword = Read-Host 'p2_backend password for TEST' -AsSecureString
        $env:P2_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $securePassword).Password
        $env:P2_RUN_DB_TESTS = '1'
    } else {
        $env:P2_RUN_DB_TESTS = '0'
    }

    & $python -B -m pytest -p no:cacheprovider --tb=short -q tests
    if ($LASTEXITCODE -ne 0) { throw "pytest failed ($LASTEXITCODE)" }
    & $python -B -m backend.api.export_contract $OutputDirectory
    if ($LASTEXITCODE -ne 0) { throw "Contract export failed ($LASTEXITCODE)" }
    & $python -B -m scripts.evaluate_policy_search (Join-Path $OutputDirectory 'rag-evaluation.csv')
    if ($LASTEXITCODE -ne 0) { throw "RAG evaluation failed ($LASTEXITCODE)" }
    Write-Output "RAG output directory: $OutputDirectory"
} finally {
    foreach ($name in $names) {
        [Environment]::SetEnvironmentVariable($name, $prior[$name], 'Process')
    }
    Remove-Variable securePassword, prior -ErrorAction SilentlyContinue
    Pop-Location
}
