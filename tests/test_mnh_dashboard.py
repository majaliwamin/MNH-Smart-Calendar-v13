from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "runtime" / "mnh_dashboard.py"


def load_module():
    spec = importlib.util.spec_from_file_location("mnh_dashboard_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeContents:
    root_dir = r"C:\Users\Researcher\Documents\MNH-Statistical-Workspace"

    def get(self, path, content=True):
        data = {
            "": [
                {"path": "STAT8100.ipynb", "type": "file", "last_modified": "2026-12-07T10:00:00Z"},
                {"path": "anc_cohort.csv", "type": "file", "last_modified": "2026-12-06T10:00:00Z"},
                {"path": "scripts", "type": "directory"},
            ],
            "scripts": [
                {"path": "scripts/clean.py", "type": "file", "last_modified": "2026-12-05T10:00:00Z"}
            ],
        }
        return {"content": data.get(path, [])}


def test_overview_counts_real_workspace_file_types_and_recent_files():
    module = load_module()
    result = module._overview(FakeContents())
    assert result["counts"]["notebooks"] == 1
    assert result["counts"]["datasets"] == 1
    assert result["counts"]["scripts"] == 1
    assert result["recent"][0]["name"] == "STAT8100.ipynb"


def test_dashboard_uses_authenticated_jupyter_handlers_and_live_api():
    source = MODULE.read_text(encoding="utf-8")
    assert "@web.authenticated" in source
    assert "/api/kernels" in source
    assert "/api/sessions" in source
    assert "setInterval(refresh,15000)" in source
    assert "No workspace files yet" in source
