# Operator only. Do not run until key expiry and provider spend settings are confirmed.
# Windows PowerShell 5.1 / PowerShell 7. Product code is not changed.
& {
    $ErrorActionPreference = 'Stop'
    $root = Join-Path $env:LOCALAPPDATA 'TEAM_HOPE\ProducerLiveSafety'
    $py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    $expectedHead = '31d6b3bf123f89476e3b32bdc371d3db937701ae'
    $expectedScope = '542b846f554b27a3394077533ca626a96797164f99746e7b290cde21dd7a57c2'
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    $resultDir = $null; $id = $null; $process = $null; $liveStarted = $false
    $code = $null; $failure = $null; $started = $null
    $oldEncoding = $env:PYTHONIOENCODING
    $oldLocation = Get-Location
    try {
        Set-Location -LiteralPath $PSScriptRoot
        if ((Read-Host 'Confirm API key expiry is valid and provider spend settings reviewed: type CONFIRMED') -cne 'CONFIRMED') { throw 'OPERATOR_SETTINGS_NOT_CONFIRMED' }
        if (!(Test-Path -LiteralPath $py)) { throw 'PYTHON_NOT_FOUND' }
        if ([string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)) { throw 'API_KEY_MISSING' }
        $branch = & git branch --show-current
        if ($LASTEXITCODE -ne 0 -or $branch -ne 'feature/ai-producer-agent') { throw 'BRANCH_MISMATCH' }
        $head = & git rev-parse HEAD
        if ($LASTEXITCODE -ne 0 -or $head -ne $expectedHead) { throw 'HEAD_MISMATCH' }
        & git diff --quiet HEAD --
        if ($LASTEXITCODE -ne 0) { throw 'TRACKED_CHANGES_DETECTED' }
        & $py -B -c "from producer_live_safety import private_root,verify_private_directory; verify_private_directory(private_root()); print('PRIVATE_STORAGE_PASS')"
        if ($LASTEXITCODE -ne 0) { throw 'PRIVATE_STORAGE_FAILED' }
        $raw = & $py -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3 --batch-seconds 240
        if ($LASTEXITCODE -ne 0) { throw 'PREPARE_FAILED' }
        $p = ($raw -join [Environment]::NewLine) | ConvertFrom-Json
        if ($p.status -ne 'PREPARED_NOT_EXECUTED' -or $p.provider -ne 'openai' -or $p.model -ne 'gpt-6.1-terra' -or $p.experiment_binding.scope_hash -cne $expectedScope -or $p.experiment_binding.approved -isnot [bool] -or $p.experiment_binding.approved -ne $false -or $p.batch_seconds -ne 240 -or $p.budget.max_requests -ne 10 -or [decimal]$p.budget.max_usd -ne 3.00) { throw 'EXPERIMENT_SCOPE_MISMATCH' }
        $l = $p.limits
        if ($l.max_model_calls -ne 5 -or $l.max_tool_calls -ne 20 -or $l.request_timeout -ne 30 -or $l.active_seconds -ne 120 -or $l.max_input_tokens -ne 200000 -or $l.max_output_tokens -ne 8192 -or [decimal]$l.case_usd -ne 1.30 -or $l.sdk_retries -ne 0) { throw 'LIMIT_MISMATCH' }
        $cases = @($p.bindings.PSObject.Properties.Name)
        if ($cases.Count -ne 2 -or $cases -cnotcontains 'L03-01' -or $cases -cnotcontains 'L03-03') { throw 'CASE_SCOPE_MISMATCH' }
        foreach ($case in $p.bindings.PSObject.Properties) {
            if ($case.Value.approved -isnot [bool] -or $case.Value.approved -ne $false) { throw 'UNEXPECTED_APPROVAL_STATE' }
        }
        $id = [string]$p.experiment_binding.experiment_id
        if ($id -cnotmatch '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$') { throw 'UUID4_REQUIRED' }
        $approvalFile = Join-Path $root "$id.approval.json"
        $candidateResults = Join-Path $root "$id.results"
        foreach ($candidate in @($approvalFile,$candidateResults,(Join-Path $root "$id.consumed.json"),(Join-Path $root "$id.ledger.json"),(Join-Path $root "$id.lock"))) {
            if (Test-Path -LiteralPath $candidate) { throw 'EXPERIMENT_ALREADY_EXISTS' }
        }
        # Permanent authorization-level guard. Never delete it after any failure.
        $launchGuard = Join-Path $root 'STEP13-20261204.launch.once'
        $guard = [IO.File]::Open($launchGuard,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try { $guard.Flush($true) } finally { $guard.Dispose() }
        New-Item -ItemType Directory -Path $candidateResults -ErrorAction Stop | Out-Null
        $resultDir = $candidateResults
        $expiry = [DateTimeOffset]::UtcNow.AddMinutes(15).ToString('o')
        $operator = 'KIM-HYUNGSUK-STEP13-20261204'
        $p.experiment_binding.approved = $true
        $p.experiment_binding.expires_at = $expiry
        $p.experiment_binding.operator_reference = $operator
        foreach ($case in $p.bindings.PSObject.Properties) {
            $case.Value.approved = $true
            $case.Value.expires_at = $expiry
            $case.Value.operator_reference = $operator
        }
        $json = @{experiment=$p.experiment_binding;cases=$p.bindings} | ConvertTo-Json -Depth 30
        $bytes = $utf8.GetBytes($json)
        $file = [IO.File]::Open($approvalFile,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try { $file.Write($bytes,0,$bytes.Length); $file.Flush($true) } finally { $file.Dispose() }
        # Child inherits the operator's existing key. No key is read or copied by Codex.
        $env:PYTHONIOENCODING = 'utf-8'
        $info = New-Object System.Diagnostics.ProcessStartInfo
        $info.FileName = $py
        $info.WorkingDirectory = $PSScriptRoot
        $info.Arguments = '-B producer_live_experiment.py --mode live --provider openai --cases 1 3 --batch-seconds 240 --approval-file "' + $approvalFile + '"'
        $info.UseShellExecute = $false
        $info.CreateNoWindow = $true
        $info.RedirectStandardOutput = $true
        $info.RedirectStandardError = $true
        $info.StandardOutputEncoding = $utf8
        $info.StandardErrorEncoding = $utf8
        $process = New-Object System.Diagnostics.Process
        $process.StartInfo = $info
        $started = [DateTimeOffset]::Now
        if (!$process.Start()) { throw 'PROCESS_START_FAILED' }
        $liveStarted = $true
        $outTask = $process.StandardOutput.ReadToEndAsync()
        $errTask = $process.StandardError.ReadToEndAsync()
        Write-Host 'FIRST_LIVE_EXPERIMENT_STARTED'
        $process.WaitForExit()
        $code = $process.ExitCode
        [IO.File]::WriteAllText((Join-Path $resultDir 'stdout.json'),$outTask.GetAwaiter().GetResult(),$utf8)
        [IO.File]::WriteAllText((Join-Path $resultDir 'stderr.txt'),$errTask.GetAwaiter().GetResult(),$utf8)
        Write-Host "LIVE_EXIT_CODE: $code"
        Write-Host 'RESULT_REVIEW_REQUIRED: exit 0 is not case success'
    }
    catch {
        $failure = 'OPERATOR_SCRIPT_FAILED_OR_INTERRUPTED'
        Write-Host 'STOPPED. Do not retry, remove guards, or reset ledgers.'
        throw
    }
    finally {
        # Remove key before reporting failures or writing execution metadata.
        Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
        $env:PYTHONIOENCODING = $oldEncoding
        if ($null -ne $process) {
            try { if ($liveStarted -and !$process.HasExited) { $process.Kill(); $process.WaitForExit() } } catch { Write-Host 'CHECK_OPERATOR_CHILD_PROCESS_STATUS' }
            $process.Dispose()
        }
        try {
            if ($null -ne $resultDir) {
                $ended = [DateTimeOffset]::Now
                $elapsed = $null
                if ($null -ne $started) { $elapsed = ($ended - $started).TotalSeconds }
                $record = @{experiment_id=$id;live_started=$liveStarted;started_at=$null;ended_at=$ended.ToString('o');elapsed_seconds=$elapsed;exit_code=$code;script_error=$failure;status='REVIEW_REQUIRED'}
                if ($null -ne $started) { $record.started_at=$started.ToString('o') }
                [IO.File]::WriteAllText((Join-Path $resultDir 'execution.json'),($record | ConvertTo-Json),$utf8)
                Write-Host "RESULT_DIRECTORY: $resultDir"
            }
        }
        finally { Set-Location -LiteralPath $oldLocation.Path; Write-Host 'SESSION_API_KEY_REMOVED' }
    }
}
