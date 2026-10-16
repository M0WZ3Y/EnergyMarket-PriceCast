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
$tokenMissing = -not $env:ENTSOE_API_TOKEN  # reported through health (exit 97), not thrown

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
# Windows toast for health alerts (built-in WinRT API; no module needed). A toast
# that fails to show is logged, never fatal: the status line on the page still has it.
function Show-Toast([string]$msg) {
    try {
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
        $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
        $texts = $xml.GetElementsByTagName("text")
        $texts.Item(0).AppendChild($xml.CreateTextNode("PriceCast")) | Out-Null
        $texts.Item(1).AppendChild($xml.CreateTextNode($msg)) | Out-Null
        $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
        [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
    } catch { "toast failed: $($_.Exception.Message)" | Out-File -Append -Encoding utf8 $log }
}

$refreshFailed = @()
if ($tokenMissing) { "ENTSOE_API_TOKEN is not set at Windows User scope" | Out-File -Append -Encoding utf8 $log }
if ($Refresh -and -not $tokenMissing) {
    foreach ($v in @("exante", "shadow")) {
        $rc = Invoke-Logged "scripts\refresh_live_model.py --variant $v"
        if ($rc -ne 0) {
            "refresh $v failed (exit $rc); serving the previous model" | Out-File -Append -Encoding utf8 $log
            $refreshFailed += $v
        }
    }
}
$rc = if ($tokenMissing) { 97 } else { Invoke-Logged "scripts\daily_run.py" }

# health: runs after every run, success or not; writes data/status.json, prints ALERT lines
$next = Get-ScheduledTask -TaskName "PriceCast*" -ErrorAction SilentlyContinue | Get-ScheduledTaskInfo |
    Where-Object { $_.NextRunTime } | Sort-Object NextRunTime | Select-Object -First 1
$nextArg = if ($next) { "--next-run-utc " + $next.NextRunTime.ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ") } else { "" }
$failedArg = if ($refreshFailed.Count) { "--refresh-failed " + ($refreshFailed -join ",") } else { "" }
$health = cmd /c "`"$py`" scripts\run_health.py --exit-code $rc $failedArg $nextArg 2>> `"$log`""
foreach ($line in $health) {
    if ($line -like "ALERT: *") { $line | Out-File -Append -Encoding utf8 $log; Show-Toast $line.Substring(7) }
}

# Publish the static site (Surge, free static hosting). Only app/forecast_site goes
# out: HTML/CSS/JS and the forecast JSON, never the repo. Needs the author's one-time
# `npx surge login` (credentials in ~/.netrc); without it the step is skipped, since
# an unattended run would hang at the login prompt. A failed deploy raises a toast
# but never fails the run. surge pinned to a release >= 2 weeks old.
$domain = "pricecast-de.surge.sh"
$netrc = Join-Path $env:USERPROFILE ".netrc"
if ((Test-Path $netrc) -and (Select-String -Path $netrc -Pattern "surge" -Quiet)) {
    $site = Join-Path $repo "app\forecast_site"
    cmd /c "npx --yes surge@0.44.4 `"$site`" $domain >> `"$log`" 2>&1"
    if ($LASTEXITCODE -ne 0) {
        "surge deploy failed (exit $LASTEXITCODE)" | Out-File -Append -Encoding utf8 $log
        Show-Toast "Publishing to $domain failed; the online page is stale. See daily_run.log."
    }
} else { "surge: not logged in, site not published (run: npx surge login)" | Out-File -Append -Encoding utf8 $log }
exit $rc
