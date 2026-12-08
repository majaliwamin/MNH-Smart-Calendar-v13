<#
MNH Calendar Windows bootstrapper (Option A).

Purpose:
  Prepare a Windows PC to run MNH Calendar locally, then hand off to the
  in-app "Python & Jupyter Setup Guide" for MNH Statistical Computing Studio
  (Jupyter) installation/repair.

What this script does (with explicit user action):
  1. Checks Windows / PowerShell.
  2. Ensures Python is available; if missing, downloads official Python Manager
     from python.org and installs it (Windows may show UAC/App Installer prompts).
  3. Downloads a pinned MNH Calendar source ZIP (GitHub release/archive URL),
     optionally verifies SHA256, and extracts it to a user-local install folder.
  4. Creates/reuses a project .venv and installs backend requirements.
  5. Creates/starts the local MNH Calendar launcher (localhost backend).

What this script does NOT do:
  - No silent bypass of UAC, SmartScreen, antivirus, or execution policy.
  - No remote-device installation. Run this on the target Windows PC.
  - No Jupyter runtime install by itself beyond launching local MNH; Jupyter
    setup is completed by the local in-app Setup Guide assistant.

Run (example):
  powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap-windows.ps1

Recommended (pinned release ZIP + checksum):
  powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap-windows.ps1 `
    -ZipUrl "https://github.com/majaliwamin/MNH-Smart-Calendar-v13/archive/refs/tags/vX.Y.Z.zip" `
    -Sha256 "<SHA256_FROM_RELEASE>"
#>
[CmdletBinding()]
param(
    [string]$Repo = "majaliwamin/MNH-Smart-Calendar-v13",
    [string]$Ref = "main",
    [string]$ZipUrl = "",
    [string]$ZipPath = "",
    [string]$Sha256 = "",
    [string]$InstallDir = $(Join-Path $env:LOCALAPPDATA "MNHCalendar\app"),
    [int]$Port = 8017,
    [switch]$NoAutostart,
    [switch]$NoLaunch,
    [switch]$ForceDownload,
    [switch]$AllowUnverified
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Write-Log {
    param([string]$Message, [string]$Level = 'INFO')
    $ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $line = "[$ts][$Level] $Message"
    Write-Host $line
    try {
        $logDir = Join-Path $env:LOCALAPPDATA 'MNHCalendar\logs'
        New-Item -ItemType Directory -Force -Path $logDir | Out-Null
        Add-Content -LiteralPath (Join-Path $logDir 'bootstrap.log') -Value $line -Encoding UTF8
    } catch { }
}

function Assert-Windows {
    if ($env:OS -ne 'Windows_NT') {
        throw 'This bootstrapper supports Windows only. Use the manual setup guide for other operating systems.'
    }
}

function Get-PythonCommand {
    $candidates = @()
    foreach ($name in @('py', 'python', 'python3')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { $candidates += $cmd.Source }
    }
    $local = Join-Path $env:LOCALAPPDATA 'Programs\Python'
    if (Test-Path $local) {
        Get-ChildItem -Path $local -Directory -Filter 'Python*' -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending |
            ForEach-Object {
                $exe = Join-Path $_.FullName 'python.exe'
                if (Test-Path $exe) { $candidates += $exe }
            }
    }
    foreach ($root in @('C:\Python', 'C:\Program Files\Python', 'C:\Program Files (x86)\Python')) {
        if (Test-Path $root) {
            Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending |
                ForEach-Object {
                    $exe = Join-Path $_.FullName 'python.exe'
                    if (Test-Path $exe) { $candidates += $exe }
                }
        }
    }
    $seen = @{}
    foreach ($c in $candidates) {
        if (-not $c -or $seen.ContainsKey($c)) { continue }
        $seen[$c] = $true
        try {
            & $c --version *> $null
            if ($LASTEXITCODE -eq 0) { return $c }
        } catch { }
    }
    return $null
}

function Install-PythonManager {
    $url = 'https://www.python.org/ftp/python/pymanager/python-manager-26.4.msix'
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    New-Item -ItemType Directory -Force -Path $downloads | Out-Null
    $dest = Join-Path $downloads 'python-manager-26.4.msix'

    if (-not (Test-Path $dest) -or ((Get-Item $dest).Length -lt 1MB) -or $ForceDownload) {
        Write-Log "Downloading official Python Manager from $url"
        $tmp = "$dest.part"
        if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force }
        Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing
        if (-not (Test-Path $tmp) -or ((Get-Item $tmp).Length -lt 1MB)) {
            throw 'Downloaded Python Manager file is missing or too small.'
        }
        Move-Item -LiteralPath $tmp -Destination $dest -Force
    } else {
        Write-Log "Using existing Python Manager download: $dest"
    }

    Write-Log 'Installing Python Manager (Windows may show an App Installer/UAC prompt; approve it to continue).'
    try {
        Add-AppxPackage -Path $dest
        Write-Log 'Python Manager package installed.'
    } catch {
        $msg = $_.Exception.Message
        if ($msg -match 'already installed|higher version') {
            Write-Log "Python Manager appears already installed: $msg" 'WARN'
        } else {
            throw "Python Manager installation failed: $msg"
        }
    }

    for ($i = 0; $i -lt 15; $i++) {
        $py = Get-PythonCommand
        if ($py) { return $py }
        Start-Sleep -Seconds 2
    }
    return (Get-PythonCommand)
}

function Ensure-Python {
    $py = Get-PythonCommand
    if ($py) {
        Write-Log "Python found: $py"
        return $py
    }
    Write-Log 'Python not found. Attempting official Python Manager install...' 'WARN'
    $py = Install-PythonManager
    if (-not $py) {
        throw @'
Python is still not available after Python Manager installation.
What to do:
  1. Open the downloaded python-manager-26.4.msix and complete Windows prompts.
  2. Close this window, open a new PowerShell window, and run this bootstrapper again.
  3. If your organisation blocks App Installer/MSIX, install Python manually from python.org, then rerun.
'@
    }
    Write-Log "Python ready: $py"
    return $py
}

function Get-ExpectedZipUrl {
    if ($ZipUrl) { return $ZipUrl }
    return "https://github.com/$Repo/archive/refs/heads/$Ref.zip"
}

function Get-Sha256Hex([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Download-MnhZip([string]$Url) {
    $tempRoot = Join-Path $env:TEMP 'MNHCalendarBootstrap'
    New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
    $name = [IO.Path]::GetFileName(([uri]$Url).AbsolutePath)
    if (-not $name) { $name = 'mnh-calendar.zip' }
    if (-not $name.ToLower().EndsWith('.zip')) { $name = "$name.zip" }
    $dest = Join-Path $tempRoot $name
    if ((Test-Path $dest) -and (-not $ForceDownload)) {
        Write-Log "Using existing downloaded ZIP: $dest"
        return $dest
    }
    Write-Log "Downloading MNH Calendar package: $Url"
    $tmp = "$dest.part"
    if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force }
    Invoke-WebRequest -Uri $Url -OutFile $tmp -UseBasicParsing
    if (-not (Test-Path $tmp) -or ((Get-Item $tmp).Length -lt 64KB)) {
        throw 'Downloaded ZIP is missing or too small.'
    }
    Move-Item -LiteralPath $tmp -Destination $dest -Force
    return $dest
}

function Resolve-ZipSource {
    if ($ZipPath) {
        if (-not (Test-Path -LiteralPath $ZipPath)) { throw "ZipPath not found: $ZipPath" }
        return (Resolve-Path -LiteralPath $ZipPath).Path
    }
    $url = Get-ExpectedZipUrl
    return (Download-MnhZip -Url $url)
}

function Confirm-ZipChecksum([string]$Path) {
    $actual = Get-Sha256Hex -Path $Path
    if ($Sha256) {
        $expected = $Sha256.Trim().ToLowerInvariant()
        if ($actual -ne $expected) {
            throw "SHA256 mismatch for $Path. Expected $expected but got $actual. Refusing to install."
        }
        Write-Log "SHA256 verified: $actual"
        return
    }
    $msg = "No SHA256 was provided for $Path (actual SHA256: $actual). For safety, use -Sha256 <value> from the release notes."
    if ($AllowUnverified) {
        Write-Log "$msg Continuing because -AllowUnverified was set." 'WARN'
        return
    }
    throw "$msg Re-run with -Sha256 <expected_hash> or pass -AllowUnverified to continue anyway."
}

function Expand-MnhZip([string]$ZipFile, [string]$Destination) {
    $tempRoot = Join-Path $env:TEMP 'MNHCalendarBootstrap'
    $extractDir = Join-Path $tempRoot ('extract-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $extractDir | Out-Null
    try {
        Expand-Archive -LiteralPath $ZipFile -DestinationPath $extractDir -Force
        $entries = @(Get-ChildItem -LiteralPath $extractDir)
        $sourceRoot = $extractDir
        if ($entries.Count -eq 1 -and $entries[0].PSIsContainer) {
            $sourceRoot = $entries[0].FullName
        }
        if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot 'backend\run.py'))) {
            throw "The downloaded package does not look like MNH Calendar (missing backend\\run.py): $sourceRoot"
        }

        New-Item -ItemType Directory -Force -Path $Destination | Out-Null
        Write-Log "Installing MNH Calendar files to: $Destination"

        # Copy app files while preserving local runtime/user data.
        $excludeNames = @('.git', '.venv', '__pycache__', 'database', 'backups', 'logs', 'node_modules')
        Get-ChildItem -LiteralPath $sourceRoot -Force | ForEach-Object {
            if ($excludeNames -contains $_.Name) { return }
            $target = Join-Path $Destination $_.Name
            if ($_.PSIsContainer) {
                if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
                Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse -Force
            } else {
                Copy-Item -LiteralPath $_.FullName -Destination $target -Force
            }
        }

        # Ensure preserved dirs exist.
        foreach ($keep in @('database', 'backups', 'logs')) {
            New-Item -ItemType Directory -Force -Path (Join-Path $Destination $keep) | Out-Null
        }
    } finally {
        try { Remove-Item -LiteralPath $extractDir -Recurse -Force -ErrorAction SilentlyContinue } catch { }
    }
}

function Ensure-VenvAndDeps([string]$ProjectRoot, [string]$PythonExe) {
    $venvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $venvPython)) {
        Write-Log 'Creating project Python virtual environment (.venv)...'
        & $PythonExe -m venv (Join-Path $ProjectRoot '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python virtual environment.' }
    } else {
        Write-Log "Using existing virtual environment: $venvPython"
    }

    & $venvPython -c "import fastapi, uvicorn" *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Log 'Installing backend requirements (first run / missing deps)...'
        & $venvPython -m pip install -r (Join-Path $ProjectRoot 'backend\requirements.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
    } else {
        Write-Log 'Backend requirements already present.'
    }
    return $venvPython
}

function Start-LocalMnh([string]$ProjectRoot) {
    $autostart = Join-Path $ProjectRoot 'scripts\install-local-autostart.ps1'
    $run = Join-Path $ProjectRoot 'run.ps1'
    $powershellExe = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'

    if (-not $NoAutostart -and (Test-Path -LiteralPath $autostart)) {
        Write-Log "Installing/starting local MNH Calendar launcher on port $Port..."
        & $powershellExe -NoProfile -ExecutionPolicy Bypass -File $autostart -Port $Port
        if ($LASTEXITCODE -ne 0) { throw 'Local autostart installation failed.' }
        return
    }

    if ($NoLaunch) {
        Write-Log 'NoLaunch requested; local server was not started.' 'WARN'
        return
    }

    if (-not (Test-Path -LiteralPath $run)) { throw "Missing run.ps1 at $run" }
    Write-Log "Starting MNH Calendar locally (manual mode, port 8000 via run.ps1)..."
    Start-Process -FilePath $powershellExe -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $run) -WorkingDirectory $ProjectRoot
}

try {
    Assert-Windows
    Write-Log 'MNH Calendar Windows bootstrapper starting.'
    Write-Log "InstallDir: $InstallDir"
    Write-Log "Repo: $Repo Ref: $Ref"

    $pythonExe = Ensure-Python
    $zip = Resolve-ZipSource
    Confirm-ZipChecksum -Path $zip
    Expand-MnhZip -ZipFile $zip -Destination $InstallDir
    [void](Ensure-VenvAndDeps -ProjectRoot $InstallDir -PythonExe $pythonExe)
    Start-LocalMnh -ProjectRoot $InstallDir

    Write-Log 'Bootstrap completed.'
    Write-Host ''
    Write-Host 'Next step (Jupyter / Statistical Computing Studio):'
    Write-Host '  1. Open MNH Calendar locally (http://127.0.0.1:8017/ by default).'
    Write-Host '  2. Go to Resources > Jupyter Notebook (or Python & Jupyter Setup Guide).'
    Write-Host '  3. Let the local Setup Guide assistant install/repair the MNH Jupyter runtime and open JupyterLab.'
    Write-Host ''
    Write-Host 'Notes:'
    Write-Host '  - This script must run on the target Windows device (a web page cannot install software remotely).'
    Write-Host '  - Windows/App Installer/UAC prompts may appear; approve them to continue.'
    Write-Host "  - Logs: $env:LOCALAPPDATA\MNHCalendar\logs\bootstrap.log"
} catch {
    Write-Log $_.Exception.Message 'ERROR'
    throw
}
