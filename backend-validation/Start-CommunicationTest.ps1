# Run the local, pinned Communication Agent integration test.
param([switch]$Check)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$agent = Join-Path $root 'agent-service'
$python = (Get-Item -LiteralPath (Join-Path $agent '.venv\Scripts\python.exe')).FullName
Push-Location -LiteralPath $agent
try {
    if ($Check) {
        & $python -B -m unittest discover -s tests -p test_real_test_runner.py
    } else {
        $backend = (Get-Item -LiteralPath (Join-Path (Split-Path -Parent $root) 'p2-backend-test-6e2a092')).FullName
        Write-Host 'Enter your p2_backend DB password once. The two TEST tokens are generated locally.'
        & $python -B .\run_real_test_backend.py --backend-worktree $backend --enable-real-test-writes --generate-test-tokens
    }
    $runExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $runExitCode
