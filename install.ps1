# Adds every reel-kit command (/orbit, /clone, /edit-reel ...) to Claude Code on Windows, then runs the one-time setup.
# Run it from the reel-kit folder in ~/.claude/skills/reel-kit. Safe to run again (it also updates the commands).
# Never overwrites a skill of yours with the same name: it skips it and says so.
#   powershell -ExecutionPolicy Bypass -File install.ps1            add the commands and set up the tools
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Remove    take the commands out again (the tools in ~/.reel-kit
#                                                                   stay; delete that folder to free 2 GB)
param([switch]$Remove)
$ErrorActionPreference = 'Continue'
$KIT = $PSScriptRoot
$SK = Join-Path $HOME '.claude\skills'
$MARK = '.reel-kit-command'   # marks a command folder this script made, so it never touches anyone else's skill
New-Item -ItemType Directory -Force -Path $SK | Out-Null
$added = 0; $skipped = @()
foreach ($d in Get-ChildItem -Directory (Join-Path $KIT 'commands')) {
  $dst = Join-Path $SK $d.Name
  $ours = Test-Path (Join-Path $dst $MARK)
  if ($Remove) { if ($ours) { Remove-Item -Recurse -Force $dst }; continue }
  if ((Test-Path $dst) -and -not $ours) { $skipped += "/$($d.Name)"; continue }
  if ($ours) { Remove-Item -Recurse -Force $dst }
  Copy-Item -Recurse $d.FullName $dst
  Set-Content -Path (Join-Path $dst $MARK) -Value 'made by reel-kit install.ps1'
  $added++
}
if ($Remove) { Write-Output 'reel-kit commands removed.'; exit 0 }
Write-Output "Added $added reel-kit commands."
if ($skipped.Count) { Write-Output ("Skipped (you already have a skill with that name): " + ($skipped -join ' ')) }
& (Join-Path $KIT 'setup.ps1')
if ($LASTEXITCODE -eq 0) { Write-Output 'Restart Claude Code, then type /edit-reel or any effect, like /orbit.' }
exit $LASTEXITCODE
