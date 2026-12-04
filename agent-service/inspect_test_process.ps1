param([Parameter(Mandatory=$true)][int]$LauncherProcessId)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$listeners = @(Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction Stop)
if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1') { throw 'Unexpected listener' }
$serverProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($listeners[0].OwningProcess)"
$ancestor = $serverProcess
$owned = $false
for ($i=0; $i -lt 6 -and $null -ne $ancestor; $i++) {
    if ($ancestor.ProcessId -eq $LauncherProcessId) { $owned=$true; break }
    $ancestor = Get-CimInstance Win32_Process -Filter "ProcessId=$($ancestor.ParentProcessId)"
}
if (-not $owned) { throw 'Listener is not owned by this test launcher' }
$parentPython = $null
if ($serverProcess.ParentProcessId -ne $LauncherProcessId) {
    $parentProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($serverProcess.ParentProcessId)"
    if ($null -ne $parentProcess -and $parentProcess.Name -ieq 'python.exe') {
        $parentPython = @{image=$parentProcess.ExecutablePath; command=$parentProcess.CommandLine}
    }
}
$connections = @(Get-NetTCPConnection -OwningProcess $serverProcess.ProcessId -State Established -ErrorAction SilentlyContinue |
    Where-Object { $_.RemotePort -eq 5432 -and $_.RemoteAddress -in @('127.0.0.1','::1') } |
    Select-Object -ExpandProperty LocalPort)
@{server_pid=[int]$serverProcess.ProcessId; server_started=$serverProcess.CreationDate.ToUniversalTime().ToString('o');
  server_path=$serverProcess.ExecutablePath; command_line=$serverProcess.CommandLine;
  python_parent=$parentPython; database_client_ports=$connections} | ConvertTo-Json -Depth 4 -Compress
