$ErrorActionPreference = "Stop"
$RuntimeRoot = Join-Path $env:LOCALAPPDATA "MNHCalendar"
$Venv = Join-Path $RuntimeRoot "jupyter-venv"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Requirements = Join-Path $PSScriptRoot "jupyter-requirements.txt"

Write-Host "MNH Statistical Computing Studio setup" -ForegroundColor Cyan
Write-Host "This installs packages into a dedicated environment; it will not alter the calendar backend Python."

$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $PythonLauncher) {
    throw "The Python launcher (py.exe) was not found. Install Python 3.12 or 3.11 from python.org and enable the Python Launcher."
}

$SelectedPython = $null
foreach ($Version in @("3.12", "3.11")) {
    & py "-$Version" --version *> $null
    if ($LASTEXITCODE -eq 0) { $SelectedPython = $Version; break }
}
if (-not $SelectedPython) {
    throw "Python 3.12 or 3.11 is required for this tested scientific stack. Python 3.15 is not selected automatically."
}

New-Item -ItemType Directory -Force -Path $RuntimeRoot | Out-Null
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    & py "-$SelectedPython" -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the dedicated virtual environment." }
}

$Python = Join-Path $Venv "Scripts\python.exe"
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $Python -m pip install -r $Requirements
if ($LASTEXITCODE -ne 0) { throw "Jupyter/scientific package installation failed. Check your internet connection and rerun this script." }
& $Python -m ipykernel install --user --name mnh-stat8100 --display-name "Python (MNH STAT 8100)"
if ($LASTEXITCODE -ne 0) { throw "Could not register the MNH kernel." }

$Launcher = Join-Path $RuntimeRoot "Start-MNH-JupyterLab.ps1"
$LauncherContent = @'
$ErrorActionPreference = "Stop"
$RuntimeRoot = Join-Path $env:LOCALAPPDATA "MNHCalendar"
$Python = Join-Path $RuntimeRoot "jupyter-venv\Scripts\python.exe"
$Launcher = Join-Path $RuntimeRoot "mnh_lab.py"
$Workspace = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "MNH-Statistical-Workspace"
if (-not (Test-Path $Python)) { throw "MNH Jupyter environment is missing. Run setup-windows.ps1 again." }
& $Python $Launcher --workspace $Workspace
'@
Set-Content -Path $Launcher -Value $LauncherContent -Encoding UTF8
Copy-Item (Join-Path $PSScriptRoot "mnh_lab.py") (Join-Path $RuntimeRoot "mnh_lab.py") -Force

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Dedicated Python: $Python"
Write-Host "Workspace: $(Join-Path ([Environment]::GetFolderPath("MyDocuments")) "MNH-Statistical-Workspace")"
Write-Host "Start JupyterLab with:"
Write-Host "  & '$Launcher'"
