# PriceCast daily run, for Windows Task Scheduler.
#
# Scheduled tasks do not inherit an interactive shell's environment, so the
# ENTSO-E token is read here from the Windows User scope at run time. It is
# never written into the task definition, a file or a command line (the token
# leaked through a command line once already; see logs/decisions.md 2026-09-02).
#
#   07:45  early ex-ante run. A65 for 2026-10-17 was first complete between
#          06:58 and 07:13 Berlin, so this usually issues the forecast ~2 h
#          before the legal-deadline run below.
#   10:15  ex-ante run: forecasts tomorrow before the 12:00 auction. Needs A65,
#          whose legal deadline is 2 h before gate closure (10:00; EU 543/2013
#          Art. 6.1b). Retries 10:45 and 11:15.
#   18:45  shadow run: adds the forecast with tomorrow's wind/solar (A69, due
#          18:00, Art. 14.1d; seen 18:14-18:30). Retry 19:30.
# Retries are safe: forecasts are write-once, so a run for a day already issued
# changes nothing but the scoring and latest.json.
# Task Scheduler fires on the PC's LOCAL clock. This PC runs Iran time
# (UTC+3:30, no DST); Berlin is +1:30 behind in summer (CEST) and +2:30 in
# winter (CET). The Iran times below are the union of both seasons, so no
# re-registration is needed at a DST switch:
#   Iran    9:15 10:15 | 11:45 12:15 12:45 13:15 13:45 | 20:15 21:00 21:15 22:00
#   CEST    7:45  8:45 | 10:15 10:45 11:15 11:45 12:15 | 18:45 19:30 19:45 20:30
#   CET     6:45  7:45 |  9:15  9:45 10:15 10:45 11:15 | 17:45 18:30 18:45 19:30
# An early run just reports "pending"; a run after 12:00 Berlin that issues a
# forecast labels it "shadow" (status is set from the clock, never assumed).
#
# Weekly model refresh: pass -Refresh (e.g. a Monday task).
#
# Register (run once, from a normal PowerShell; <repo> = this repo's path):
#   foreach ($t in "09:15","10:15","11:45","12:15","12:45","13:15","13:45","20:15","21:00","21:15","22:00") { schtasks /Create /SC DAILY /ST $t /TN "PriceCast $($t -replace ':','')" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"<repo>\scripts\run_daily.ps1\"" }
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
