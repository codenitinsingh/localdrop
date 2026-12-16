# Creates a Windows Startup shortcut so LocalDrop launches automatically at login.
$projectRoot = Split-Path -Parent $PSScriptRoot
$runBat = Join-Path $projectRoot "run.bat"
$startupDir = [Environment]::GetFolderPath("Startup")
$shortcutPath = Join-Path $startupDir "LocalDrop.lnk"

$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $runBat
$shortcut.WorkingDirectory = $projectRoot
$shortcut.WindowStyle = 7  # Minimized
$shortcut.Description = "LocalDrop Wi-Fi File Transfer & Sync"
$shortcut.Save()

Write-Host "[OK] Startup shortcut created at: $shortcutPath" -ForegroundColor Green
