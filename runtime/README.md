# MNH local Jupyter runtime

This is the first local-runtime foundation for the STAT 8100 workspace. It
starts a **real JupyterLab server and Python kernel**; it does not emulate
notebook execution in the calendar browser.

## Windows installation

From the repository root, open PowerShell and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\runtime\setup-windows.ps1
```

The setup selects Python 3.12, falling back to 3.11. It deliberately does not
select Python 3.15 automatically. It installs JupyterLab and the STAT 8100
scientific stack into a separate environment under
`%LOCALAPPDATA%\MNHCalendar\jupyter-venv`; the calendar backend environment
is not modified.

Setup also creates a Desktop shortcut named **MNH Statistical Computing Studio**. Double-click it to start the local Studio dashboard; the PowerShell window stays open while the server runs. The dashboard is served by the same authenticated Jupyter Server process.

You can also start the workspace from PowerShell:

```powershell
& "$env:LOCALAPPDATA\MNHCalendar\Start-MNH-JupyterLab.ps1"
```

Notebooks and uploaded data are stored in
`Documents\MNH-Statistical-Workspace`, not inside the Git checkout.
The terminal stays open while JupyterLab runs. Press Ctrl+C in that terminal
to stop the server.

## Security and operational behaviour

- The server binds to `127.0.0.1` only; it is not reachable from other devices.
- A fresh, cryptographically random Jupyter token is generated for each run.
- XSRF protection remains enabled. The token is not stored in the repository.
- If port 8888 is busy, the launcher checks the next 20 ports.
- Startup is health-checked before the browser is opened.
- Server output is recorded in `jupyter-server.log` in the workspace.
- The local runtime is separate from the Render-hosted calendar. A hosted
  website cannot safely start a process on a visitor's Windows computer; a
  local companion/launcher is required for that integration.

## Supported stack

See `jupyter-requirements.txt`. Optional package installation should be
reviewed before adding packages. This baseline does not install a local LLM,
Docker, Node.js, or paid service.

## MNH notebook error assistant

The installer also places a local IPython startup extension in the isolated
profile. It recognises a limited set of common errors (missing imports,
missing packages, missing DataFrame columns, syntax errors and common type
mismatches) and displays an explanation with a proposed correction.

The assistant never rewrites a cell that has already run. Review and use these
commands in a notebook cell:

- `mnh_diagnose()` — re-open the explanation for the latest error.
- `mnh_accept()` — insert the proposed correction as a new editable cell.
- `mnh_reject()` — dismiss the proposal without changing notebook content.
- `mnh_undo()` — insert the original cell text as a new editable cell after
  accepting a correction.

This is a conservative notebook-level assistant, not yet a JupyterLab toolbar
extension or an AI code generator. Unknown errors are left to the normal
traceback rather than receiving guessed code.

## Current scope and next integration steps

The local JupyterLab runtime and notebook-level error assistant are separate
from the hosted calendar. The in-calendar paired-device handshake, dedicated
statistical QA panel and a native JupyterLab toolbar extension remain future
integration work. Do not represent those as completed by this launcher.


## MNH Studio home dashboard

The launcher opens a lightweight dashboard served by an authenticated
Jupyter Server extension in the same process as JupyterLab. It reads workspace
file metadata through the server ContentsManager and obtains kernel/session
status from Jupyter's own APIs; it does not fabricate metrics or create a
second Python server.

The dashboard links into the genuine JupyterLab file browser and Launcher. It
does not replace notebook execution or pretend to be a statistical analysis
engine. The in-calendar paired-device handshake, dedicated statistical QA
panel and a native JupyterLab toolbar extension remain future integration
work. Do not represent those as completed by this launcher.
