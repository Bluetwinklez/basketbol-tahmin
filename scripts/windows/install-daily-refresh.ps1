<#
Creates (or replaces) one Windows scheduled task that starts the GitHub data refresh every day at
09:30 Istanbul time. The task only asks GitHub to start the workflow; nothing is collected on this PC.
Needs the GitHub CLI, signed in once with "gh auth login". See docs/daily-workflow.md.

  powershell -ExecutionPolicy Bypass -File scripts\windows\install-daily-refresh.ps1
  powershell -ExecutionPolicy Bypass -File scripts\windows\install-daily-refresh.ps1 -Remove
#>
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$name = 'Basketbol Tahmin gunluk guncelleme'
$repo = 'Bluetwinklez/basketbol-tahmin'

if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
    Write-Host "Removed: $name"
    exit 0
}

$gh = (Get-Command gh.exe -ErrorAction SilentlyContinue).Source
if (-not $gh) { throw 'GitHub CLI (gh) not found. Install it, then run: gh auth login' }
& $gh auth status --hostname github.com
if ($LASTEXITCODE -ne 0) { throw 'GitHub CLI is not signed in. Run: gh auth login' }

$action = New-ScheduledTaskAction -Execute $gh -Argument "workflow run sports-data.yml --repo $repo --ref main"
$trigger = New-ScheduledTaskTrigger -Daily -At '09:30'
# 06:30 UTC is 09:30 in Istanbul all year. The Z keeps it there whatever time zone this PC uses.
$trigger.StartBoundary = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd') + 'T06:30:00Z'
# StartWhenAvailable: if the PC was off at 09:30, the task runs soon after it is on again.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Get-ScheduledTaskInfo -TaskName $name | Select-Object TaskName, NextRunTime
Write-Host 'Installed. To try it now: Start-ScheduledTask -TaskName' "'$name'"
