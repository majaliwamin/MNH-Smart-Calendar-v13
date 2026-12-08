"""Local MNH Statistical Computing Studio runtime detection/install/launch.

Local-only by design. A hosted web page cannot inspect/install software on a
remote device; these endpoints only work when the browser is using a local MNH
Calendar backend on the same machine.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from app.config import PROJECT_ROOT

FRONTEND_DIR = PROJECT_ROOT / "frontend"
NOTEBOOK_NAME = "stat8100_biostatistics_epidemiology_practical.ipynb"
NOTEBOOK_PATH = (FRONTEND_DIR / "resources" / NOTEBOOK_NAME).resolve()
WORKSPACE_NAME = "MNH-Statistical-Workspace"
SHORTCUT_NAME = "MNH Statistical Computing Studio.lnk"
KERNEL_NAME = "mnh-stat8100"
KERNEL_DISPLAY = "MNH STAT 8100 (Python)"
REQUIRED_PACKAGES = [
    "jupyterlab",
    "ipykernel",
    "numpy",
    "pandas",
    "scipy",
    "statsmodels",
    "matplotlib",
    "seaborn",
    "openpyxl",
]
PY_MANAGER_URL = "https://www.python.org/ftp/python/pymanager/python-manager-26.4.msix"
PY_MANAGER_FILE = "python-manager-26.4.msix"

_INSTALL_LOCK = threading.Lock()
_INSTALL_THREAD: threading.Thread | None = None
_JUPYTER_PROC: subprocess.Popen | None = None
_PROC_LOCK = threading.Lock()

STAGES = [
    ("detect_platform", "Detect platform and existing runtime"),
    ("obtain_python", "Ensure Python is installed (Windows Python Manager if needed)"),
    ("create_venv", "Create dedicated MNH virtual environment"),
    ("install_packages", "Install JupyterLab and required libraries"),
    ("register_kernel", "Register mnh-stat8100 Jupyter kernel"),
    ("create_workspace", "Create MNH workspace and config"),
    ("create_shortcut", "Create desktop shortcut (Step 06)"),
    ("verify_runtime", "Verify runtime and Python kernel execution"),
    ("launch_jupyter", "Open JupyterLab (Step 07)"),
]


def _ps_quote(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def _win_local_appdata() -> Path:
    base = os.getenv("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
    return Path(base)


def runtime_home() -> Path:
    override = os.getenv("MNH_JUPYTER_HOME", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if os.name == "nt":
        return (_win_local_appdata() / "MNHCalendar").resolve()
    return (Path.home() / ".mnh-calendar").resolve()


def workspace_dir() -> Path:
    override = os.getenv("MNH_JUPYTER_WORKSPACE", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if os.name == "nt":
        return (Path.home() / "Documents" / WORKSPACE_NAME).resolve()
    return (Path.home() / WORKSPACE_NAME).resolve()


def manifest_path() -> Path:
    return runtime_home() / "jupyter-runtime.json"


def install_status_path() -> Path:
    return runtime_home() / "jupyter-install-status.json"


def install_log_path() -> Path:
    return runtime_home() / "logs" / "jupyter-install.log"


def launcher_path() -> Path:
    return runtime_home() / ("launch-mnh-statistical-studio.ps1" if os.name == "nt" else "launch-mnh-statistical-studio.sh")


def launcher_cmd_path() -> Path:
    return runtime_home() / "launch-mnh-statistical-studio.cmd"


def venv_dir() -> Path:
    return runtime_home() / "jupyter-venv"


def venv_python() -> Path:
    if os.name == "nt":
        return venv_dir() / "Scripts" / "python.exe"
    return venv_dir() / "bin" / "python"


def _desktop_dir() -> Path:
    override = os.getenv("MNH_JUPYTER_DESKTOP", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if os.name == "nt":
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                capture_output=True, text=True, timeout=10, check=False,
            )
            val = (out.stdout or "").strip()
            if val:
                return Path(val)
        except Exception:
            pass
    return Path.home() / "Desktop"


def desktop_shortcut_path() -> Path:
    return _desktop_dir() / SHORTCUT_NAME


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _log(msg: str) -> None:
    try:
        p = install_log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def _run(cmd: list[str], *, timeout: int = 120, cwd: str | None = None, env: dict | None = None) -> dict[str, Any]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env, check=False)
        return {"ok": proc.returncode == 0, "code": proc.returncode, "stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip(), "cmd": cmd}
    except Exception as exc:
        return {"ok": False, "code": None, "stdout": "", "stderr": str(exc), "cmd": cmd}


def _python_works(exe: str | Path) -> bool:
    try:
        r = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=15, check=False)
        return r.returncode == 0
    except Exception:
        return False


def _find_system_python() -> str | None:
    env_py = os.getenv("MNH_JUPYTER_SYSTEM_PYTHON", "").strip()
    candidates: list[str] = []
    if env_py:
        candidates.append(env_py)
    for name in ("py", "python", "python3"):
        w = shutil.which(name)
        if w:
            candidates.append(w)
    if os.name == "nt":
        local = Path(os.getenv("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local"))
        for p in sorted((local / "Programs" / "Python").glob("Python*/python.exe"), reverse=True):
            candidates.append(str(p))
        for p in sorted(Path(r"C:\Python").glob("*/python.exe"), reverse=True):
            candidates.append(str(p))
    seen = set()
    for c in candidates:
        if c in seen:
            continue
        seen.add(c)
        if _python_works(c):
            return c
    return None


def _manifest_default() -> dict[str, Any]:
    return {
        "schema": 1,
        "app": "MNH Statistical Computing Studio",
        "kernel_name": KERNEL_NAME,
        "kernel_display": KERNEL_DISPLAY,
        "notebook": NOTEBOOK_NAME,
        "notebook_path": str(NOTEBOOK_PATH),
        "workspace": str(workspace_dir()),
        "runtime_home": str(runtime_home()),
        "venv": str(venv_dir()),
        "launcher": str(launcher_path()),
        "shortcut": str(desktop_shortcut_path()),
    }


def _save_manifest(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    m = _read_json(manifest_path())
    base = _manifest_default()
    base.update(m)
    if extra:
        base.update(extra)
    base["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write_json(manifest_path(), base)
    return base


def _status_default() -> dict[str, Any]:
    return {
        "state": "idle",  # idle|running|success|error
        "stage": None,
        "stage_label": None,
        "percent": 0,
        "message": "",
        "error": None,
        "stages": {k: {"label": label, "state": "pending", "message": ""} for k, label in STAGES},
        "started_at": None,
        "updated_at": None,
        "log": str(install_log_path()),
    }


def get_install_status() -> dict[str, Any]:
    s = _read_json(install_status_path())
    if not s:
        s = _status_default()
    # normalize stages
    base = _status_default()
    base.update({k: v for k, v in s.items() if k != "stages"})
    stages = base["stages"]
    for k, v in (s.get("stages") or {}).items():
        if k in stages and isinstance(v, dict):
            stages[k].update(v)
    base["stages"] = stages
    return base


def _set_status(update: dict[str, Any]) -> dict[str, Any]:
    s = get_install_status()
    s.update(update)
    s["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write_json(install_status_path(), s)
    return s


def _set_stage(stage: str, state: str, message: str = "", *, percent: int | None = None, overall: str | None = None, error: str | None = None) -> dict[str, Any]:
    s = get_install_status()
    stages = s.get("stages") or {}
    if stage in stages:
        stages[stage]["state"] = state
        if message:
            stages[stage]["message"] = message
    label = dict(STAGES).get(stage, stage)
    s["stages"] = stages
    s["stage"] = stage
    s["stage_label"] = label
    s["message"] = message or label
    if percent is not None:
        s["percent"] = percent
    if overall:
        s["state"] = overall
    if error is not None:
        s["error"] = error
    s["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write_json(install_status_path(), s)
    _log(f"[{state}] {stage}: {message}")
    return s

def _package_installed(python_exe: str, package: str) -> bool:
    mod = {
        "jupyterlab": "jupyterlab",
        "ipykernel": "ipykernel",
        "numpy": "numpy",
        "pandas": "pandas",
        "scipy": "scipy",
        "statsmodels": "statsmodels",
        "matplotlib": "matplotlib",
        "seaborn": "seaborn",
        "openpyxl": "openpyxl",
    }.get(package, package)
    r = _run([python_exe, "-c", f"import importlib.util,sys; sys.exit(0 if importlib.util.find_spec({mod!r}) else 1)"], timeout=30)
    return bool(r.get("ok"))


def _jupyterlab_version(python_exe: str) -> str | None:
    r = _run([python_exe, "-m", "jupyter", "lab", "--version"], timeout=30)
    out = (r.get("stdout") or r.get("stderr") or "").strip()
    if r.get("ok") and out:
        return out.splitlines()[-1].strip()
    r2 = _run([python_exe, "-c", "import jupyterlab; print(jupyterlab.__version__)"], timeout=30)
    out2 = (r2.get("stdout") or r2.get("stderr") or "").strip()
    return out2.splitlines()[-1].strip() if r2.get("ok") and out2 else None


def _kernel_registered(python_exe: str) -> bool:
    r = _run([python_exe, "-m", "jupyter", "kernelspec", "list", "--json"], timeout=30)
    if r.get("ok"):
        try:
            data = json.loads(r.get("stdout") or "{}")
            specs = (data.get("kernelspecs") or {})
            return KERNEL_NAME in specs
        except Exception:
            pass
    r2 = _run([python_exe, "-m", "jupyter", "kernelspec", "list"], timeout=30)
    text = ((r2.get("stdout") or "") + "\n" + (r2.get("stderr") or ""))
    return KERNEL_NAME.lower() in text.lower()


def _shortcut_info() -> dict[str, Any]:
    p = desktop_shortcut_path()
    info: dict[str, Any] = {"name": SHORTCUT_NAME, "path": str(p), "exists": p.exists(), "target": None, "arguments": None, "working_dir": None}
    if not p.exists() or os.name != "nt":
        return info
    ps = (
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({_ps_quote(str(p))}); "
        "[pscustomobject]@{TargetPath=$s.TargetPath;Arguments=$s.Arguments;WorkingDirectory=$s.WorkingDirectory} | ConvertTo-Json -Compress"
    )
    r = _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=20)
    if r.get("ok") and r.get("stdout"):
        try:
            obj = json.loads(r["stdout"])
            info["target"] = obj.get("TargetPath")
            info["arguments"] = obj.get("Arguments")
            info["working_dir"] = obj.get("WorkingDirectory")
        except Exception:
            pass
    return info


def _runtime_python() -> str | None:
    vp = venv_python()
    if vp.exists() and _python_works(vp):
        return str(vp)
    return None


def detect_runtime(*, deep: bool = False) -> dict[str, Any]:
    home = runtime_home()
    ws = workspace_dir()
    vp = venv_python()
    manifest = _read_json(manifest_path())
    status = get_install_status()
    sys_py = _find_system_python()
    rt_py = _runtime_python()
    pkg_python = rt_py

    packages: dict[str, bool] = {}
    if pkg_python:
        for pkg in REQUIRED_PACKAGES:
            packages[pkg] = _package_installed(pkg_python, pkg)
    else:
        for pkg in REQUIRED_PACKAGES:
            packages[pkg] = False

    shortcut = _shortcut_info()
    checks = {
        "os": {"name": os.name, "platform": sys.platform},
        "runtime_home": {"path": str(home), "exists": home.exists()},
        "workspace": {"path": str(ws), "exists": ws.exists()},
        "manifest": {"path": str(manifest_path()), "exists": manifest_path().exists()},
        "venv": {"path": str(venv_dir()), "exists": venv_dir().exists(), "python": str(vp), "python_exists": vp.exists()},
        "launcher": {"path": str(launcher_path()), "exists": launcher_path().exists(), "cmd_exists": launcher_cmd_path().exists()},
        "shortcut": shortcut,
        "system_python": {"ok": bool(sys_py), "executable": sys_py},
        "venv_python": {"ok": bool(rt_py), "executable": rt_py},
        "packages": packages,
        "jupyterlab_version": _jupyterlab_version(pkg_python) if pkg_python and packages.get("jupyterlab") else None,
        "kernel_registered": _kernel_registered(pkg_python) if pkg_python and packages.get("jupyterlab") and packages.get("ipykernel") else False,
        "notebook": {"name": NOTEBOOK_NAME, "path": str(NOTEBOOK_PATH), "exists": NOTEBOOK_PATH.exists()},
        "python_execution": None,
        "scientific_stack_import": None,
    }

    required_ok = {
        "venv_python": bool(rt_py),
        "jupyterlab": bool(packages.get("jupyterlab")),
        "ipykernel": bool(packages.get("ipykernel")),
        "numpy": bool(packages.get("numpy")),
        "pandas": bool(packages.get("pandas")),
        "scipy": bool(packages.get("scipy")),
        "statsmodels": bool(packages.get("statsmodels")),
        "matplotlib": bool(packages.get("matplotlib")),
        "kernel_registered": bool(checks["kernel_registered"]),
        "workspace": bool(ws.exists()),
        "launcher": bool(launcher_path().exists()),
        "shortcut": bool(shortcut.get("exists")),
        "notebook": bool(NOTEBOOK_PATH.exists()),
    }
    core_keys = ["venv_python", "jupyterlab", "ipykernel", "numpy", "pandas", "scipy", "statsmodels", "matplotlib", "kernel_registered", "workspace", "launcher", "shortcut", "notebook"]
    core_ok = all(required_ok.get(k) for k in core_keys)
    any_installed = any([venv_dir().exists(), launcher_path().exists(), shortcut.get("exists"), ws.exists(), manifest_path().exists(), runtime_home().exists()])
    missing = [k for k, v in required_ok.items() if not v]

    if deep and rt_py:
        pe = _run([rt_py, "-c", "import json,sys,platform; print(json.dumps({'ok':True,'py':sys.version.split()[0],'platform':platform.platform()}))"], timeout=30)
        if pe.get("ok"):
            try:
                checks["python_execution"] = json.loads((pe.get("stdout") or "{}").strip().splitlines()[-1])
            except Exception:
                checks["python_execution"] = {"ok": True, "output": pe.get("stdout")}
        else:
            checks["python_execution"] = {"ok": False, "error": pe.get("stderr") or pe.get("stdout")}
        smoke = _run([rt_py, "-c", "import numpy,pandas,scipy,statsmodels,matplotlib,seaborn,openpyxl; import jupyterlab; print('ok')"], timeout=60)
        checks["scientific_stack_import"] = {"ok": smoke.get("ok"), "output": smoke.get("stdout") or smoke.get("stderr")}

    deep_ok = True
    if deep:
        deep_ok = bool((checks.get("python_execution") or {}).get("ok")) and bool((checks.get("scientific_stack_import") or {}).get("ok"))

    install_state = (status or {}).get("state")
    if core_ok and (not deep or deep_ok):
        state = "installed_and_operational"
        action = "launch"
        message = "MNH runtime is installed and operational on this device."
    elif core_ok and deep and not deep_ok:
        state = "installed_but_unhealthy"
        action = "repair"
        message = "MNH runtime is installed but failed health checks. Repair is recommended."
    elif install_state in {"running", "starting"}:
        state = "partially_installed"
        action = "resume_install"
        message = "MNH runtime installation is in progress."
    elif any_installed:
        state = "partially_installed"
        action = "resume_install"
        message = "MNH runtime is partially installed on this device. Resume installation."
    else:
        state = "not_installed"
        action = "install"
        message = "MNH Python/Jupyter runtime is not installed on this device."

    return {
        "ok": True,
        "state": state,
        "action": action,
        "message": message,
        "missing": missing,
        "required_ok": required_ok,
        "checks": checks,
        "manifest": manifest,
        "install_status": status,
        "paths": {
            "runtime_home": str(home),
            "workspace": str(ws),
            "venv_python": str(vp),
            "launcher": str(launcher_path()),
            "shortcut": str(desktop_shortcut_path()),
            "manifest": str(manifest_path()),
            "install_status": str(install_status_path()),
            "install_log": str(install_log_path()),
            "notebook": str(NOTEBOOK_PATH),
        },
        "platform_supported_for_auto_install": os.name == "nt",
        "python_manager_url": PY_MANAGER_URL,
    }


def _ensure_workspace() -> Path:
    ws = workspace_dir()
    ws.mkdir(parents=True, exist_ok=True)
    target = ws / NOTEBOOK_NAME
    if not target.exists() and NOTEBOOK_PATH.exists():
        try:
            shutil.copy2(NOTEBOOK_PATH, target)
        except Exception:
            pass
    return ws


def _ensure_venv(system_python: str) -> tuple[bool, str]:
    vp = venv_python()
    if vp.exists() and _python_works(vp):
        return True, f"Virtual environment already exists: {venv_dir()}"
    venv_dir().parent.mkdir(parents=True, exist_ok=True)
    _log(f"Creating venv with {system_python}")
    r = _run([system_python, "-m", "venv", str(venv_dir())], timeout=300)
    if not r.get("ok"):
        return False, (r.get("stderr") or r.get("stdout") or "Failed to create virtual environment")
    if not _python_works(vp):
        return False, "Virtual environment was created but python.exe is not working."
    return True, f"Virtual environment ready: {venv_dir()}"


def _install_packages(venv_py: str) -> tuple[bool, str]:
    _run([venv_py, "-m", "pip", "install", "--upgrade", "pip"], timeout=600)
    cmd = [venv_py, "-m", "pip", "install", "--upgrade", *REQUIRED_PACKAGES]
    _log("Installing packages: " + " ".join(REQUIRED_PACKAGES))
    r = _run(cmd, timeout=1800)
    if not r.get("ok"):
        tail = "\n".join(((r.get("stdout") or "") + "\n" + (r.get("stderr") or "")).strip().splitlines()[-12:])
        return False, f"Package installation failed. {tail}".strip()
    return True, "Required packages installed."


def _register_kernel(venv_py: str) -> tuple[bool, str]:
    cmd = [venv_py, "-m", "ipykernel", "install", "--user", "--name", KERNEL_NAME, "--display-name", KERNEL_DISPLAY]
    r = _run(cmd, timeout=180)
    if not r.get("ok"):
        return False, (r.get("stderr") or r.get("stdout") or "Kernel registration failed")
    return True, f"Kernel registered: {KERNEL_NAME}"


def _write_launcher() -> tuple[bool, str]:
    home = runtime_home()
    home.mkdir(parents=True, exist_ok=True)
    ws = workspace_dir()
    nb = ws / NOTEBOOK_NAME
    if not nb.exists() and NOTEBOOK_PATH.exists():
        nb = NOTEBOOK_PATH
    vpy = venv_python()
    if os.name == "nt":
        ps = "$ErrorActionPreference = 'Stop'\n"
        ps += "$VenvPython = " + _ps_quote(str(vpy)) + "\n"
        ps += "$WorkDir = " + _ps_quote(str(ws)) + "\n"
        ps += "$Notebook = " + _ps_quote(str(nb)) + "\n"
        ps += "if (-not (Test-Path -LiteralPath $VenvPython)) { Write-Error 'MNH runtime Python not found. Run the MNH Python & Jupyter Setup Guide installer.'; exit 1 }\n"
        ps += "Set-Location -LiteralPath $WorkDir\n"
        ps += "& $VenvPython -m jupyter lab --notebook-dir=$WorkDir $Notebook\n"
        launcher_path().write_text(ps, encoding="utf-8")
        cmd = "@echo off\r\n"
        cmd += "powershell -NoProfile -ExecutionPolicy Bypass -File " + _ps_quote(str(launcher_path())) + "\r\n"
        launcher_cmd_path().write_text(cmd, encoding="utf-8")
    else:
        sh = "#!/usr/bin/env bash\nset -e\n"
        sh += "VENV_PY=" + json.dumps(str(vpy)) + "\n"
        sh += "WORKDIR=" + json.dumps(str(ws)) + "\n"
        sh += "NOTEBOOK=" + json.dumps(str(nb)) + "\n"
        sh += "cd \"$WORKDIR\"\nexec \"$VENV_PY\" -m jupyter lab --notebook-dir=\"$WORKDIR\" \"$NOTEBOOK\"\n"
        launcher_path().write_text(sh, encoding="utf-8")
        try:
            os.chmod(launcher_path(), 0o755)
        except Exception:
            pass
    _save_manifest({"launcher": str(launcher_path()), "launcher_cmd": str(launcher_cmd_path())})
    return True, f"Launcher written: {launcher_path()}"


def _create_shortcut() -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Desktop shortcut creation is only automated on Windows in this version."
    shortcut = desktop_shortcut_path()
    shortcut.parent.mkdir(parents=True, exist_ok=True)
    target = str(Path(os.getenv("WINDIR", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    args = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File " + _ps_quote(str(launcher_path()))
    workdir = str(workspace_dir())
    icon = str(venv_python()) if venv_python().exists() else target
    ps_lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        "$Shortcut = $WshShell.CreateShortcut(" + _ps_quote(str(shortcut)) + ")",
        "$Shortcut.TargetPath = " + _ps_quote(target),
        "$Shortcut.Arguments = " + _ps_quote(args),
        "$Shortcut.WorkingDirectory = " + _ps_quote(workdir),
        "$Shortcut.IconLocation = " + _ps_quote(icon),
        "$Shortcut.Description = 'MNH Statistical Computing Studio (JupyterLab)'",
        "$Shortcut.Save()",
    ]
    r = _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "; ".join(ps_lines)], timeout=30)
    if not r.get("ok"):
        return False, (r.get("stderr") or r.get("stdout") or "Failed to create desktop shortcut")
    info = _shortcut_info()
    if not info.get("exists"):
        return False, "Shortcut command ran but shortcut file was not found."
    _save_manifest({"shortcut": str(shortcut), "shortcut_target": info.get("target"), "shortcut_arguments": info.get("arguments")})
    return True, f"Desktop shortcut created: {shortcut}"


def _download_python_manager() -> tuple[bool, str, Path | None]:
    if os.name != "nt":
        return False, "Python Manager auto-download is only supported on Windows.", None
    downloads = Path.home() / "Downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    dest = downloads / PY_MANAGER_FILE
    if dest.exists() and dest.stat().st_size > 1024 * 1024:
        return True, f"Python Manager installer already exists: {dest}", dest
    _log(f"Downloading Python Manager from {PY_MANAGER_URL}")
    try:
        req = urllib.request.Request(PY_MANAGER_URL, headers={"User-Agent": "MNH-Smart-Calendar/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        if len(data) < 1024 * 1024:
            return False, "Downloaded Python Manager file looks too small; download may have failed.", None
        tmp = dest.with_suffix(dest.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
        return True, f"Downloaded Python Manager: {dest}", dest
    except Exception as exc:
        return False, f"Could not download Python Manager automatically: {exc}", None


def _install_python_manager(msix: Path) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Python Manager installation is only supported on Windows."
    ps = "Add-AppxPackage -Path " + _ps_quote(str(msix))
    _log(f"Installing Python Manager: {msix}")
    r = _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=600)
    if not r.get("ok"):
        msg = (r.get("stderr") or r.get("stdout") or "Add-AppxPackage failed").strip()
        lower = msg.lower()
        if "already installed" in lower or "higher version" in lower:
            return True, "Python Manager appears to already be installed."
        return False, msg
    return True, "Python Manager installed."


def _is_jupyter_running() -> bool:
    with _PROC_LOCK:
        proc = _JUPYTER_PROC
        return proc is not None and proc.poll() is None


def _ensure_python_ready() -> tuple[bool, str, str | None]:
    """Return (ok, message, python_exe). Installs Python Manager on Windows if no Python found."""
    sys_py = _find_system_python()
    if sys_py:
        return True, f"Python found: {sys_py}", sys_py
    if os.name != "nt":
        return False, "Python was not found. Automatic Python installation is only supported on Windows. Install Python 3.11+ using your OS package manager, then retry.", None
    ok, msg, msix = _download_python_manager()
    if not ok:
        return False, msg, None
    ok2, msg2 = _install_python_manager(msix)
    if not ok2:
        return False, msg2 + " You may need to run the downloaded Python Manager installer manually and approve Windows prompts.", None
    # After install, py launcher may need a moment/path refresh; try common locations.
    for _ in range(10):
        sys_py = _find_system_python()
        if sys_py:
            return True, f"Python available after Python Manager install: {sys_py}", sys_py
        time.sleep(2)
    # as fallback try py -3
    py = shutil.which("py")
    if py and _python_works(py):
        return True, f"Python launcher available: {py}", py
    return False, "Python Manager installed, but Python is not yet available in this session. Close and reopen MNH Calendar, then click Install/Resume.", None


def run_install_or_repair(*, force: bool = False) -> dict[str, Any]:
    """Idempotent local install/repair. Safe to resume."""
    with _INSTALL_LOCK:
        status = get_install_status()
        if status.get("state") == "running" and not force:
            return {"ok": True, "started": False, "already_running": True, "status": status}
        status = _status_default()
        status["state"] = "running"
        status["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        status["message"] = "Starting MNH Statistical Computing Studio setup..."
        status["percent"] = 1
        _write_json(install_status_path(), status)
        _log("=== MNH Jupyter runtime install/repair started ===")

    def work() -> None:
        try:
            _set_stage("detect_platform", "running", "Detecting platform and current MNH runtime...", percent=5, overall="running")
            det = detect_runtime(deep=False)
            _save_manifest({"last_detect_before_install": {"state": det.get("state"), "missing": det.get("missing")}})
            _set_stage("detect_platform", "done", f"Detected: {det.get('state')}", percent=10, overall="running")

            # Python
            _set_stage("obtain_python", "running", "Checking Python / Python Manager...", percent=15, overall="running")
            ok, msg, sys_py = _ensure_python_ready()
            if not ok:
                _set_stage("obtain_python", "error", msg, percent=15, overall="error", error=msg)
                return
            _set_stage("obtain_python", "done", msg, percent=25, overall="running")

            # venv
            _set_stage("create_venv", "running", "Creating/verifying dedicated MNH virtual environment...", percent=30, overall="running")
            _ensure_workspace()  # make sure home/workspace exists
            runtime_home().mkdir(parents=True, exist_ok=True)
            ok, msg = _ensure_venv(sys_py)
            if not ok:
                _set_stage("create_venv", "error", msg, percent=30, overall="error", error=msg)
                return
            _save_manifest({"system_python": sys_py, "venv_python": str(venv_python())})
            _set_stage("create_venv", "done", msg, percent=40, overall="running")

            vp = str(venv_python())

            # packages
            _set_stage("install_packages", "running", "Installing/verifying JupyterLab and required libraries...", percent=45, overall="running")
            ok, msg = _install_packages(vp)
            if not ok:
                _set_stage("install_packages", "error", msg, percent=55, overall="error", error=msg)
                return
            _set_stage("install_packages", "done", msg, percent=65, overall="running")

            # kernel
            _set_stage("register_kernel", "running", "Registering mnh-stat8100 Jupyter kernel...", percent=70, overall="running")
            ok, msg = _register_kernel(vp)
            if ok:
                _set_stage("register_kernel", "done", msg, percent=75, overall="running")
            else:
                # kernel registration failure is important but do not leave runtime unusable if launch works
                _set_stage("register_kernel", "error", msg + " (You can still open JupyterLab; kernel may need repair.)", percent=75, overall="running")
                # continue

            # workspace/config
            _set_stage("create_workspace", "running", "Creating workspace and MNH runtime config...", percent=80, overall="running")
            ws = _ensure_workspace()
            _save_manifest({"workspace": str(ws), "notebook_path": str(ws / NOTEBOOK_NAME)})
            _set_stage("create_workspace", "done", f"Workspace ready: {ws}", percent=85, overall="running")

            # launcher + shortcut
            _set_stage("create_shortcut", "running", "Creating launcher and Desktop shortcut (Step 06)...", percent=88, overall="running")
            ok, msg = _write_launcher()
            if not ok:
                _set_stage("create_shortcut", "error", msg, percent=90, overall="error", error=msg)
                return
            ok2, msg2 = _create_shortcut()
            if not ok2:
                # On non-Windows or restricted environments, keep explicit error.
                _set_stage("create_shortcut", "error", msg2, percent=92, overall="error", error=msg2)
                return
            _set_stage("create_shortcut", "done", msg2, percent=93, overall="running")

            # verify
            _set_stage("verify_runtime", "running", "Verifying JupyterLab, packages, kernel, and real Python execution...", percent=95, overall="running")
            det2 = detect_runtime(deep=True)
            if det2.get("state") != "installed_and_operational":
                missing = ", ".join(det2.get("missing") or [])
                msg = "Verification found missing/unhealthy components: " + (missing or det2.get("state"))
                _set_stage("verify_runtime", "error", msg, percent=97, overall="error", error=msg)
                _save_manifest({"last_verify": det2})
                return
            _save_manifest({"last_verify": {"state": det2.get("state"), "missing": det2.get("missing"), "at": time.strftime("%Y-%m-%dT%H:%M:%S")}})
            _set_stage("verify_runtime", "done", "Runtime verified.", percent=98, overall="running")

            # launch
            _set_stage("launch_jupyter", "running", "Starting JupyterLab and opening dashboard (Step 07)...", percent=99, overall="running")
            launch = launch_jupyter(open_browser=True)
            if not launch.get("ok"):
                msg = launch.get("error") or "JupyterLab launch failed after installation."
                _set_stage("launch_jupyter", "error", msg, percent=99, overall="error", error=msg)
                return
            _set_stage("launch_jupyter", "done", launch.get("message") or "JupyterLab launched.", percent=100, overall="success")
            _set_status({"state": "success", "error": None, "message": launch.get("message") or "MNH Statistical Computing Studio is ready."})
            _log("=== MNH Jupyter runtime install/repair completed ===")
        except Exception as exc:
            _log(f"Install failed: {exc}")
            _set_status({"state": "error", "error": str(exc), "message": f"Installation failed: {exc}"})

    global _INSTALL_THREAD
    _INSTALL_THREAD = threading.Thread(target=work, name="mnh-jupyter-install", daemon=True)
    _INSTALL_THREAD.start()
    return {"ok": True, "started": True, "already_running": False, "status": get_install_status()}


def start_install_or_repair(*, force: bool = False) -> dict[str, Any]:
    return run_install_or_repair(force=force)


def launch_jupyter(*, open_browser: bool = True) -> dict[str, Any]:
    """Launch JupyterLab using the MNH-managed venv. Returns only after start command issued."""
    global _JUPYTER_PROC
    if os.name != "nt" and os.getenv("MNH_ALLOW_NONWINDOWS_JUPYTER_AUTOINSTALL", "").strip() != "1":
        # still allow launch if runtime exists, but this function is used by windows flow primarily
        pass
    det = detect_runtime(deep=False)
    if det.get("state") not in {"installed_and_operational", "installed_but_unhealthy", "partially_installed"}:
        # allow partial if core launch components exist
        pass
    vp = venv_python()
    if not vp.exists():
        return {"ok": False, "error": "MNH runtime Python was not found. Run installation first.", "state": det.get("state")}
    if not _package_installed(str(vp), "jupyterlab"):
        return {"ok": False, "error": "JupyterLab is not installed in the MNH runtime. Run installation/repair.", "state": det.get("state")}
    ws = _ensure_workspace()
    nb = ws / NOTEBOOK_NAME
    if not nb.exists() and NOTEBOOK_PATH.exists():
        try:
            shutil.copy2(NOTEBOOK_PATH, nb)
        except Exception:
            nb = NOTEBOOK_PATH
    # Reuse if process alive
    with _PROC_LOCK:
        if _JUPYTER_PROC is not None and _JUPYTER_PROC.poll() is None:
            return {"ok": True, "already_running": True, "message": "JupyterLab is already running.", "workspace": str(ws), "notebook": str(nb)}
        cmd = [str(vp), "-m", "jupyter", "lab", "--notebook-dir", str(ws)]
        # Opening the notebook file directly is convenient; Jupyter will open it.
        cmd.append(str(nb))
        _log("Launching JupyterLab: " + " ".join(cmd))
        kwargs: dict[str, Any] = {
            "cwd": str(ws),
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "DETACHED_PROCESS", 0)
        else:
            kwargs["start_new_session"] = True
        try:
            _JUPYTER_PROC = subprocess.Popen(cmd, **kwargs)
        except Exception as exc:
            return {"ok": False, "error": f"Failed to start JupyterLab: {exc}"}
    return {"ok": True, "already_running": False, "message": "JupyterLab starting in your browser.", "workspace": str(ws), "notebook": str(nb), "python": str(vp)}


def get_runtime_status(*, deep: bool = False) -> dict[str, Any]:
    det = detect_runtime(deep=deep)
    det["install_status"] = get_install_status()
    det["jupyter_process_running"] = _is_jupyter_running()
    return det
