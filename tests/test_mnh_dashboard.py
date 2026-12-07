from __future__ import annotations

import asyncio
import importlib.util
import sys
import types
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "runtime" / "mnh_dashboard.py"


def load_module():
    # Keep these unit tests runnable without installing the full Jupyter stack.
    jupyter_server = types.ModuleType("jupyter_server")
    base = types.ModuleType("jupyter_server.base")
    handlers = types.ModuleType("jupyter_server.base.handlers")
    handlers.JupyterHandler = type("JupyterHandler", (), {})
    utils = types.ModuleType("jupyter_server.utils")
    utils.url_path_join = lambda *parts: "/".join(p.strip("/") for p in parts if p)
    tornado = types.ModuleType("tornado")
    web = types.SimpleNamespace(authenticated=lambda fn: fn)
    tornado.web = web
    saved = {name: sys.modules.get(name) for name in (
        "jupyter_server", "jupyter_server.base", "jupyter_server.base.handlers",
        "jupyter_server.utils", "tornado"
    )}
    sys.modules.update({
        "jupyter_server": jupyter_server,
        "jupyter_server.base": base,
        "jupyter_server.base.handlers": handlers,
        "jupyter_server.utils": utils,
        "tornado": tornado,
    })
    try:
        spec = importlib.util.spec_from_file_location("mnh_dashboard_test", MODULE)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        for name, previous in saved.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous
        sys.modules.pop("mnh_dashboard_test", None)


class FakeContents:
    root_dir = r"C:\Users\Researcher\Documents\MNH-Statistical-Workspace"

    def get(self, path, content=True):
        data = {
            "": [
                {"path": "STAT8100.ipynb", "type": "notebook", "last_modified": "2026-12-07T10:00:00Z"},
                {"path": "anc_cohort.csv", "type": "file", "last_modified": "2026-12-06T10:00:00Z"},
                {"path": "scripts", "type": "directory"},
            ],
            "scripts": [
                {"path": "scripts/clean.py", "type": "file", "last_modified": "2026-12-05T10:00:00Z"}
            ],
        }
        return {"content": data.get(path, [])}


def test_overview_counts_workspace_file_types_and_recent_files():
    module = load_module()
    result = asyncio.run(module._overview(FakeContents()))
    assert result["counts"]["notebooks"] == 1
    assert result["counts"]["datasets"] == 1
    assert result["counts"]["scripts"] == 1
    assert result["recent"][0]["name"] == "STAT8100.ipynb"


def test_dashboard_is_authenticated_and_reads_live_jupyter_status():
    source = MODULE.read_text(encoding="utf-8")
    assert "@web.authenticated" in source
    assert "/api/kernels" in source
    assert "/api/sessions" in source
    assert "setInterval(refresh,15000)" in source
    assert "No workspace files yet" in source
    assert "/mnh-dashboard/api/overview" in source
