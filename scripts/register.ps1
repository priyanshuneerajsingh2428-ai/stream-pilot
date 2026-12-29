$ErrorActionPreference='Stop'
$start=Join-Path (Split-Path $PSScriptRoot) 'start.ps1'
$action=New-ScheduledTaskAction -Execute powershell.exe -Argument ('-NoProfile -File "'+$start+'" -NoBrowser')
$trigger=New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName 'StreamPilotLocalStudio' -Action $action -Trigger $trigger -Settings $settings -Description 'Start StreamPilot at sign-in. Missed broadcasts are skipped.'
