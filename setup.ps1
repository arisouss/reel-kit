# reel-kit one-time setup for Windows. Safe to run again: it skips what is already there and prints READY at the end.
# Everything goes into ~/.reel-kit (about 2 GB): a Python environment, the video renderer, two small AI models
# (speech-to-text and the person cutout) and the sound effects. Nothing is sent anywhere.
# Missing ffmpeg, Node or Python are installed with winget (built into Windows 10 and 11), for this user, no admin.
#   powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = 'Continue'
$KIT = $PSScriptRoot
$T = if ($env:REEL_KIT_TOOLS) { $env:REEL_KIT_TOOLS } else { Join-Path $HOME '.reel-kit' }
New-Item -ItemType Directory -Force -Path $T | Out-Null

function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Add-NewPath {
  # winget changes the PATH for new windows only; pick the new entries up in this one too
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + $env:Path
}
function Get-Tool($cmd, $id, $what) {
  if (Have $cmd) { return }
  if (-not (Have 'winget')) { Write-Output "NEED_$($what): install $what, then run this again (winget is missing on this computer)"; exit 1 }
  Write-Output "Installing $what (one time)..."
  winget install --id $id -e --silent --scope user --accept-source-agreements --accept-package-agreements | Out-Null
  if ($LASTEXITCODE -ne 0) { winget install --id $id -e --silent --accept-source-agreements --accept-package-agreements | Out-Null }
  Add-NewPath
  if (-not (Have $cmd)) { Write-Output "NEED_RESTART: $what was installed. Close and reopen Claude Code, then run setup again."; exit 1 }
}
function Find-Python {
  # Python 3.10 to 3.12 (mediapipe does not support every newer version yet). Returns the py launcher flag, or 'python'.
  if (Have 'py') {
    foreach ($v in '-3.12', '-3.11', '-3.10') { py $v -c "import sys" 2>$null | Out-Null; if ($LASTEXITCODE -eq 0) { return $v } }
  }
  if (Have 'python') {
    $ver = python -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if (@('3.10', '3.11', '3.12') -contains "$ver".Trim()) { return 'python' }
  }
  return $null
}

Get-Tool 'ffmpeg' 'Gyan.FFmpeg' 'FFMPEG'
Get-Tool 'node' 'OpenJS.NodeJS.LTS' 'NODE'
$PY = Find-Python
if (-not $PY) {
  Get-Tool 'py' 'Python.Python.3.12' 'PYTHON'
  $PY = Find-Python
  if (-not $PY) { Write-Output "NEED_PYTHON: install Python 3.12 from python.org, then run this again"; exit 1 }
}

$VPY = Join-Path $T 'venv\Scripts\python.exe'
if (-not (Test-Path $VPY)) {
  $VENV = Join-Path $T 'venv'
  if ($PY -eq 'python') { python -m venv $VENV } else { py $PY -m venv $VENV }
  if ($LASTEXITCODE -ne 0) { Write-Output "SETUP FAILED: could not make the Python environment"; exit 1 }
}
# the rest runs the reel-kit Python by its fixed name, from its own folder
Push-Location (Join-Path $T 'venv\Scripts')
.\python.exe -c "import mediapipe, cv2, PIL, numpy, faster_whisper" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
  Write-Output "Installing the Python parts (one time, 2 to 4 minutes)..."
  .\python.exe -m pip install -q --upgrade pip
  .\python.exe -m pip install -q -r (Join-Path $KIT 'fx\requirements.txt')
  if ($LASTEXITCODE -ne 0) { Pop-Location; Write-Output "SETUP FAILED: pip could not install the Python parts"; exit 1 }
}

# the renderer (Remotion: free for individuals and teams of up to 3, see remotion.dev/license), the cutout model and
# the sound effects: the same step on Mac and Windows. It prints READY at the end.
.\python.exe (Join-Path $KIT 'scripts\setup_tools.py')
$code = $LASTEXITCODE
Pop-Location
exit $code
