# PriceCast daily run, for Windows Task Scheduler.
#
# Scheduled tasks do not inherit an interactive shell's environment, so the
# ENTSO-E token is read here from the Windows User scope at run time. It is
# never written into the task definition, a file or a command line (the token
# leaked through a command line once already; see logs/decisions.md 2026-09-02).
#
#   09:30  ex-ante run: forecasts tomorrow before the 12:00 auction (needs A65)
#   18:45  shadow run: adds the forecast with tomorrow's wind/solar (A69 ~18:15)
#
# Weekly model refresh: pass -Refresh (e.g. a Monday task).
#
# Register (run once, from an elevated or normal PowerShell):
#   schtasks /Create /SC DAILY /ST 09:30 /TN "PriceCast exante" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"<repo>\scripts\run_daily.ps1\""
#   schtasks /Create /SC DAILY /ST 18:45 /TN "PriceCast shadow" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"<repo>\scripts\run_daily.ps1\""
param([switch]$Refresh)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$env:ENTSOE_API_TOKEN = [Environment]::GetEnvironmentVariable('ENTSOE_API_TOKEN', 'User')
if (-not $env:ENTSOE_API_TOKEN) { throw "ENTSOE_API_TOKEN is not set at Windows User scope" }

$log = Join-Path $repo "data\live_cache\daily_run.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$py = Join-Path $repo ".venv\Scripts\python.exe"
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -Append -Encoding utf8 $log

# Native commands run through cmd: in Windows PowerShell 5.1, stderr from a
# native exe (TensorFlow's startup banner) becomes a terminating error under
# ErrorActionPreference=Stop. cmd redirects it to the log and keeps the exit code.
function Invoke-Logged([string]$cmdArgs) {
    cmd /c "`"$py`" $cmdArgs >> `"$log`" 2>&1"
    return $LASTEXITCODE
}
if ($Refresh) {
    foreach ($v in @("exante", "shadow")) {
        $rc = Invoke-Logged "scripts\refresh_live_model.py --variant $v"
        if ($rc -ne 0) { "refresh $v failed (exit $rc); serving the previous model" | Out-File -Append -Encoding utf8 $log }
    }
}
exit (Invoke-Logged "scripts\daily_run.py")
