$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/ARIJIT-off/DRIFT_LOCK.git"
$InstallDir = "$HOME\DRIFTLOCK"

Write-Host "[DRIFTLOCK] Installing to $InstallDir..." -ForegroundColor Green

if (Test-Path "$InstallDir\.git") {
    Set-Location $InstallDir
    git pull
} else {
    if (Test-Path $InstallDir) {
        Remove-Item -Recurse -Force $InstallDir
    }
    git clone $RepoUrl $InstallDir
    Set-Location $InstallDir
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& ".\.venv\Scripts\Activate.ps1"
python -m pip install --upgrade pip
pip install -r requirements.txt

$LauncherDir = "$env:LOCALAPPDATA\Microsoft\WindowsApps"
if (Test-Path $LauncherDir) {
    $CmdContent = "@echo off`r`ncd /d `"$InstallDir`"`r`n`"$InstallDir\.venv\Scripts\python.exe`" -m src.driftlock_cli %*"
    Set-Content -Path "$LauncherDir\DRIFT_LOCK.cmd" -Value $CmdContent -Encoding ascii
    Write-Host "[DRIFTLOCK] Command 'DRIFT_LOCK' registered. You can run 'DRIFT_LOCK' from any PowerShell window." -ForegroundColor Green
}

python -m src.driftlock_cli
