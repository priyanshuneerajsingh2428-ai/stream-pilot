param([switch]$OptionalVoice,[switch]$RebuildUI)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Require-Success { if ($LASTEXITCODE -ne 0) { throw "Command failed. Read the output above." } }
if (!(Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "Install FFmpeg (winget install Gyan.FFmpeg), reopen PowerShell, then retry." }
if (!(Test-Path .venv\Scripts\python.exe)) {
  if (Get-Command py -ErrorAction SilentlyContinue) {
    py -3.12 -m venv .venv
  } else { python -m venv .venv }
  Require-Success
}
$py = ".\.venv\Scripts\python.exe"
& $py -c "import sys; assert sys.version_info[:2] in [(3,11),(3,12)], 'Install Python 3.12 and recreate .venv' "
Require-Success
& $py -m pip install -r requirements.txt
Require-Success
if ($OptionalVoice) { & $py -m pip install -r requirements-optional.txt; Require-Success }
if ($RebuildUI -or !(Test-Path "frontend\dist\index.html")) {
  Push-Location frontend
  try { node --version; Require-Success; npm.cmd ci; Require-Success; npm.cmd run build; Require-Success } finally { Pop-Location }
}
Write-Host "Installed video adapters"
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion
Write-Host "Audio devices"
Get-CimInstance Win32_SoundDevice | Select-Object Name,Status
if (!(Test-Path "$env:ProgramFiles\obs-studio\bin\64bit\obs64.exe")) { Write-Warning "OBS not found at default location. Rehearsals still work." }
New-Item -ItemType Directory -Force -Path "$HOME\.streampilot" | Out-Null
& $py -m scripts.check
Require-Success
Write-Host "Ready. Run .\start.ps1"
