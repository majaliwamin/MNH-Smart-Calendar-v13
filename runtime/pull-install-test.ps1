param([string]$RepositoryPath = (Get-Location).Path)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path $RepositoryPath).Path
$RemoteBranch = "feature/local-jupyter-runtime"
$WorktreePath = "$RepoRoot-jupyter-runtime-test"

function Invoke-Git {
    param([string[]]$GitArgs)
    & git -C $RepoRoot @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "Git command failed: git $($GitArgs -join ' ')" }
}

Write-Host "MNH Calendar: isolated Jupyter runtime pull/install/test" -ForegroundColor Cyan
Write-Host "Existing checkout: $RepoRoot"
Write-Host "Test worktree:     $WorktreePath"

& git -C $RepoRoot rev-parse --show-toplevel *> $null
if ($LASTEXITCODE -ne 0) { throw "Run this script from inside a valid MNH-Smart-Calendar-v13 Git checkout." }

# GitHub occasionally resets HTTP/2 pack streams on slower connections.
# Force HTTP/1.1 and retry transient fetch failures without touching the user's checkout.
$FetchSucceeded = $false
for ($Attempt = 1; $Attempt -le 4; $Attempt++) {
    Write-Host "Fetching development branch (attempt $Attempt of 4)..." -ForegroundColor Yellow
    & git -c http.version=HTTP/1.1 -C $RepoRoot fetch --no-tags origin $RemoteBranch
    if ($LASTEXITCODE -eq 0) {
        $FetchSucceeded = $true
        break
    }
    if ($Attempt -lt 4) {
        $Delay = $Attempt * 5
        Write-Warning "Fetch was interrupted. Retrying in $Delay seconds..."
        Start-Sleep -Seconds $Delay
    }
}
if (-not $FetchSucceeded) {
    throw "GitHub fetch failed after four attempts. The local checkout and files remain untouched; rerun this same installer once the connection is stable."
}

if (Test-Path $WorktreePath) {
    & git -C $WorktreePath rev-parse --is-inside-work-tree *> $null
    if ($LASTEXITCODE -ne 0) { throw "The test folder exists but is not a Git worktree. No files were changed: $WorktreePath" }

    $Dirty = & git -C $WorktreePath status --porcelain
    if ($Dirty) { throw "The isolated test worktree has local changes. Preserve them before updating: $WorktreePath" }

    & git -C $WorktreePath checkout --detach "origin/$RemoteBranch"
    if ($LASTEXITCODE -ne 0) { throw "Could not update the isolated test worktree." }
} else {
    Invoke-Git @("worktree", "add", "--detach", $WorktreePath, "origin/$RemoteBranch")
}

$Setup = Join-Path (Join-Path $WorktreePath "runtime") "setup-windows.ps1"
$Smoke = Join-Path (Join-Path $WorktreePath "runtime") "smoke_test.py"

Write-Host ""
Write-Host "[1/3] Installing isolated MNH Jupyter environment..." -ForegroundColor Yellow
& $Setup
if ($LASTEXITCODE -ne 0) { throw "Jupyter environment setup failed. Review the error above." }

$Python = Join-Path (Join-Path $env:LOCALAPPDATA "MNHCalendar") "jupyter-venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "Dedicated Jupyter Python was not created: $Python" }

Write-Host ""
Write-Host "[2/3] Verifying package versions..." -ForegroundColor Yellow
& $Python -c "import sys,jupyterlab,ipykernel,numpy,pandas,scipy,statsmodels; print('Python:',sys.version); print('JupyterLab:',jupyterlab.__version__); print('NumPy:',numpy.__version__); print('pandas:',pandas.__version__); print('SciPy:',scipy.__version__); print('statsmodels:',statsmodels.__version__)"
if ($LASTEXITCODE -ne 0) { throw "Scientific package import test failed." }

Write-Host ""
Write-Host "[3/3] Starting real JupyterLab and executing a real Python kernel cell..." -ForegroundColor Yellow
& $Python $Smoke
if ($LASTEXITCODE -ne 0) {
    $Log = Join-Path (Join-Path ([Environment]::GetFolderPath("MyDocuments")) "MNH-Statistical-Workspace") "smoke-server.log"
    if (Test-Path $Log) { Write-Host "Jupyter server log:"; Get-Content $Log -Tail 80 }
    throw "End-to-end JupyterLab/kernel smoke test failed."
}

Write-Host ""
Write-Host "ALL LOCAL JUPYTER RUNTIME TESTS PASSED." -ForegroundColor Green
Write-Host "Isolated source worktree: $WorktreePath"
Write-Host "Your original checkout and its uncommitted files were not switched or overwritten."
