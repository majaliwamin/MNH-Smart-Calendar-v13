$ErrorActionPreference = "Stop"
$RuntimeRoot = Join-Path $env:LOCALAPPDATA "MNHCalendar"
$Venv = Join-Path $RuntimeRoot "jupyter-venv"
$Requirements = Join-Path $PSScriptRoot "jupyter-requirements.txt"

Write-Host "MNH Statistical Computing Studio setup" -ForegroundColor Cyan
Write-Host "This installs packages into a dedicated environment; it will not alter the calendar backend Python."

$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $PythonLauncher) {
    throw "The Python launcher (py.exe) was not found. Install Python 3.12 or 3.11 and enable the Python Launcher."
}

# The Python Install Manager may expose uv-managed runtimes under aliases such
# as Astral/CPython3.12.14. Discover the executable path instead of assuming
# that "py -3.12" is a registered alias.
$PythonCandidates = @(& py -0p 2>$null)
$SelectedPython = $null
foreach ($Preferred in @("3.12", "3.11")) {
    $CandidateLine = $PythonCandidates | Where-Object { $_ -match [regex]::Escape($Preferred) } | Select-Object -First 1
    if ($CandidateLine -and $CandidateLine -match '([A-Za-z]:\\.*?python(?:w)?\.exe)\s*$') {
        $CandidatePath = $Matches[1]
        if (Test-Path $CandidatePath) {
            $SelectedPython = $CandidatePath
            break
        }
    }
}

if (-not $SelectedPython) {
    throw "Could not locate an installed Python 3.12 or 3.11 executable from 'py -0p'. Python 3.15 is not selected automatically."
}

$SelectedVersion = & $SelectedPython --version
if ($LASTEXITCODE -ne 0) { throw "The selected Python executable could not run: $SelectedPython" }
Write-Host "Selected runtime: $SelectedVersion ($SelectedPython)" -ForegroundColor Green

New-Item -ItemType Directory -Force -Path $RuntimeRoot | Out-Null
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    & $SelectedPython -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the dedicated virtual environment." }
}

$Python = Join-Path $Venv "Scripts\python.exe"
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $Python -m pip install -r $Requirements
if ($LASTEXITCODE -ne 0) { throw "Jupyter/scientific package installation failed. Check your internet connection and rerun this script." }
& $Python -m ipykernel install --user --name mnh-stat8100 --display-name "Python (MNH STAT 8100)"
if ($LASTEXITCODE -ne 0) { throw "Could not register the MNH kernel." }

# Limit numerical thread pools so NumPy/OpenBLAS start reliably on machines
# with little free memory. jupyter_client merges these into the kernel env.
$KernelSpec = Join-Path $env:APPDATA "jupyter\kernels\mnh-stat8100\kernel.json"
if (Test-Path $KernelSpec) {
    $KernelConfig = Get-Content -Raw $KernelSpec | ConvertFrom-Json
    $KernelConfig.env = [pscustomobject]@{
        OPENBLAS_NUM_THREADS = "1"
        OMP_NUM_THREADS = "1"
        MKL_NUM_THREADS = "1"
        NUMEXPR_NUM_THREADS = "1"
    }
    $KernelConfig | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 $KernelSpec
}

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
Copy-Item (Join-Path $PSScriptRoot "mnh_assistant.py") (Join-Path $RuntimeRoot "mnh_assistant.py") -Force
Copy-Item (Join-Path $PSScriptRoot "mnh_dashboard.py") (Join-Path $RuntimeRoot "mnh_dashboard.py") -Force

# Enable the dashboard as a same-process, authenticated Jupyter Server extension.
$ConfigDir = Join-Path $RuntimeRoot "jupyter-config"
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
$ServerConfig = @'
c.ServerApp.jpserver_extensions = {"mnh_dashboard": True}
'@
Set-Content -Path (Join-Path $ConfigDir "jupyter_server_config.py") -Value $ServerConfig -Encoding UTF8

# Load the assistant automatically in each MNH kernel, using a private IPython profile.
$StartupDir = Join-Path $RuntimeRoot "ipython\profile_default\startup"
New-Item -ItemType Directory -Force -Path $StartupDir | Out-Null
$StartupContent = @'
import sys
from pathlib import Path
_runtime = Path.home() / "AppData" / "Local" / "MNHCalendar"
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))
try:
    get_ipython().run_line_magic("load_ext", "mnh_assistant")
except Exception as exc:
    print("MNH assistant could not load:", exc)
'@
Set-Content -Path (Join-Path $StartupDir "10-mnh-assistant.py") -Value $StartupContent -Encoding UTF8

# Create a real Windows Desktop shortcut so the user can start the local
# JupyterLab workspace with one double-click, without opening PowerShell first.
$Workspace = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "MNH-Statistical-Workspace"
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "MNH Statistical Computing Studio.lnk"
$PowerShellExe = Join-Path $PSHOME "powershell.exe"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $PowerShellExe
$Shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$Launcher`""
$Shortcut.WorkingDirectory = $Workspace
$Shortcut.Description = "Start the local MNH STAT 8100 JupyterLab workspace"
$Shortcut.IconLocation = "$Python,0"
$Shortcut.Save()

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Dedicated Python: $Python"
Write-Host "Workspace: $Workspace"
Write-Host "Desktop shortcut: $ShortcutPath"
Write-Host "Start JupyterLab with:"
Write-Host "  & '$Launcher'"
