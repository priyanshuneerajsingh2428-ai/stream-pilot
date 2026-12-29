param([switch]$KickWebhook,[switch]$NoBrowser)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$py=Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path $py)) {throw "Run .\setup.ps1 first."}
$env:SP_KICK_HOOK=if ($KickWebhook) {"1"} else {"0"}
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {throw 'Port 8000 is already in use.'}
if (!$NoBrowser) {
  Start-Process powershell.exe -WindowStyle Hidden -ArgumentList '-NoProfile','-Command', 'for($i=0;$i -lt 40;$i++){try{Invoke-RestMethod http://127.0.0.1:8000/api/state -TimeoutSec 1 | Out-Null; Start-Process http://127.0.0.1:8000;break}catch{Start-Sleep -Seconds 1}}'
}
Write-Host "StreamPilot is at http://127.0.0.1:8000. Keep this terminal open. Use End session before Ctrl+C."
& $py -m backend.main
