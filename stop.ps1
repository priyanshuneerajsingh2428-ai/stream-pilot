$ErrorActionPreference='Stop'
try {
  Invoke-RestMethod -Uri http://127.0.0.1:8000/api/panic -Method Post -ContentType 'application/json' -Headers @{'X-Studio'='1'} -Body '{}' -TimeoutSec 8 | Out-Null
  Write-Host "Emergency stop requested and schedules cleared. Verify OBS and the channel. Ctrl+C in the server terminal to exit."
} catch {
  Write-Warning 'Studio unreachable. Trying direct OBS emergency stop.'
  Set-Location $PSScriptRoot
  & .\.venv\Scripts\python.exe -m scripts.emergency
}
