"""Tests for the local MNH Jupyter launcher; no server process is started."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "runtime" / "mnh_lab.py"


def load_launcher():
    spec = importlib.util.spec_from_file_location("mnh_lab", LAUNCHER)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_launcher_is_a_real_jupyter_server_entrypoint():
    source = LAUNCHER.read_text(encoding="utf-8")
    assert 'sys.executable, "-m", "jupyterlab"' in source
    assert "--ip=127.0.0.1" in source
    assert "--ServerApp.allow_remote_access=False" in source
    assert "--ServerApp.disable_check_xsrf=False" in source
    assert "--ServerApp.token={token}" in source
    assert "/api/status" in source
    assert 'url.split("?", 1)[0].rsplit("/", 1)[0]' in source
    assert "/mnh-dashboard?token={token}" in source
    assert "JUPYTER_CONFIG_DIR" in source
    assert "PYTHONPATH" in source
    # Launch the venv's own JupyterLab, not a jupyter-lab.exe from PATH.
    assert '"jupyter", "lab"' not in source


def test_workspace_defaults_to_documents_folder():
    module = load_launcher()
    assert module.default_workspace() == Path.home() / "Documents" / "MNH-Statistical-Workspace"


def test_port_selection_uses_loopback_and_finds_an_available_port():
    module = load_launcher()
    port = module.available_port(18987)
    assert 18987 <= port <= 19007


def test_windows_installer_keeps_runtime_separate_from_backend():
    installer = (ROOT / "runtime" / "setup-windows.ps1").read_text(encoding="utf-8")
    assert 'Join-Path $env:LOCALAPPDATA "MNHCalendar"' in installer
    assert '@("3.12", "3.11")' in installer
    assert "backend\\venv" not in installer.lower()
    assert "pip install -r $Requirements" in installer
    assert 'CreateShortcut($ShortcutPath)' in installer
    assert 'MNH Statistical Computing Studio.lnk' in installer
    assert '$Shortcut.Save()' in installer
    assert 'mnh_dashboard.py' in installer
    assert 'jpserver_extensions' in installer
