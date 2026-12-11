"""Regression coverage for cloud-synchronised Resources code editing."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _build() -> str:
    config = (ROOT / "backend" / "app" / "config.py").read_text(encoding="utf-8")
    match = re.search(r'BUILD_ID\s*=\s*"([^"]+)"', config)
    assert match, "BUILD_ID missing from backend/app/config.py"
    return match.group(1)


BUILD = _build()
PAGES = (
    "alternative-python-guide-must-teaching-slides.html",
    "chi-square-test-lab.html",
    "hypothesis-testing-lab.html",
    "python-command-library.html",
    "python-jupyter-windows-setup-simulation.html",
    "python-statistical-tests-glossary.html",
    "stat-8100-biostatistics-python-workbook.html",
    "stat8100_practical_companion.html",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def controller(tree: str) -> Path:
    return ROOT / tree / "resources" / "js" / "code-edit.js"


def test_frontend_and_static_site_share_cloud_controller():
    front = read(controller("frontend"))
    site = read(controller("site"))
    assert front == site
    assert "MNHCodeEdit" in front
    assert "MNH_RESOURCE_EDIT_PASSWORD" not in front
    assert '"/api/resource-code/"' in front
    assert "fetchPageCloud" in front
    assert "mnh.codeedit.backup.v1" in front
    assert "Review Local Edit" in front
    assert "central cloud storage is authoritative" in front.lower()
    for label in ("Enable Editing", "Save Changes", "Copy Code", "Download Code", "Restore Original"):
        assert label in front


def test_controller_uses_custom_dialogs_not_native_blocking_dialogs():
    source = read(controller("frontend"))
    assert re.search(r"\b(?:alert|confirm|prompt)\s*\(", source) is None
    assert "function showDialog(options)" in source
    assert "function confirmDialog(" in source
    assert "aria-modal" in source


def test_all_resource_pages_load_config_and_controller_once():
    for tree in ("frontend", "site"):
        for name in PAGES:
            source = read(ROOT / tree / "resources" / name)
            config_versions = re.findall(
                r'<script src="\\./js/code-edit-config\\.js\\?v=([^"]+)"></script>', source
            )
            controller_versions = re.findall(
                r'<script src="\\./js/code-edit\\.js\\?v=([^"]+)"></script>', source
            )
            assert len(config_versions) == 1
            assert controller_versions == config_versions


def test_page_selectors_cover_all_supported_resource_renderers():
    source = read(controller("frontend"))
    expected = {
        "python-command-library.html": '.c > pre:not(.o)',
        "python-statistical-tests-glossary.html": 'pre[id^="code-"] > code',
        "chi-square-test-lab.html": ".code-wrap pre > code",
        "hypothesis-testing-lab.html": ".code-wrap pre > code",
        "python-jupyter-windows-setup-simulation.html": ".cmd pre > code",
        "stat8100_practical_companion.html": ".code-wrap pre > code",
        "stat-8100-biostatistics-python-workbook.html": ".card > pre",
        "alternative-python-guide-must-teaching-slides.html": ".card > pre",
    }
    for page, selector in expected.items():
        assert page.replace(".", "\\.") in source
        assert selector in source


def test_builders_emit_cloud_editor_config_and_controller():
    glossary = read(ROOT / "scripts" / "build_statistical_glossary.py")
    practical = read(ROOT / "scripts" / "build_stat8100_practical.py")
    assert '<script src="./js/code-edit-config.js?v={BUILD}"></script>' in glossary
    assert '<script src="./js/code-edit.js?v={BUILD}"></script>' in glossary
    assert "CODE_EDIT_QUERY" in practical
    assert '<script src="./js/code-edit-config.js?v={CODE_EDIT_QUERY}"></script>' in practical
    assert '<script src="./js/code-edit.js?v={CODE_EDIT_QUERY}"></script>' in practical
    assert re.search(r'CODE_EDIT_QUERY = "[^"]+"', practical)


def test_service_workers_cache_controller_and_its_config():
    for tree in ("frontend", "site"):
        source = read(ROOT / tree / "service-worker.js")
        assert "code-edit.js" in source
        assert "code-edit-config.js" in source
        assert f'const BUILD = "{BUILD}"' in source


def test_build_identifiers_match_backend_frontend_and_static_site():
    config = read(ROOT / "backend" / "app" / "config.py")
    index = read(ROOT / "frontend" / "index.html")
    site_index = read(ROOT / "site" / "index.html")
    build_json = json.loads(read(ROOT / "site" / "build.json"))
    # Canonical served-app build comes from backend config.
    assert f'BUILD_ID = "{BUILD}"' in config
    assert f'const BUILD = "{BUILD}"' in read(ROOT / "frontend" / "service-worker.js")
    # Frontend shell may carry an independent build marker, but must be present.
    assert re.search(r'window\.MNH_BUILD="[^"]+"', index)
    # Static/site copy must remain internally consistent.
    site_build = build_json["build"]
    assert f'window.MNH_BUILD="{site_build}"' in site_index
    assert f'const BUILD = "{site_build}"' in read(ROOT / "site" / "service-worker.js")


def test_code_blocks_are_read_only_until_server_authorization():
    source = read(controller("frontend"))
    assert 'el.setAttribute("contenteditable", "true")' in source
    assert 'request(baseUrl() + "/api/resource-code/authorize", "POST"' in source
    assert 'el.setAttribute("data-mnh-code-editing", "true")' in source
    assert 'setStatus(status, "Read-only' in source
    assert 'setStatus(status, "Saved to cloud' in source


def test_cloud_saves_use_revisions_and_preserve_unsaved_edits():
    source = read(controller("frontend"))
    assert "revision: revision" in source
    assert "pendingCloud = data" in source
    assert "if (dirty && incomingRevision > revision)" in source
    assert "unsaved draft is protected" in source
    assert "Review Cloud Version" in source
    assert "localSet(backupKey(id), textOf(el))" in source


def test_legacy_local_edits_are_explicitly_migrated_and_backed_up():
    source = read(controller("frontend"))
    assert "localGet(storageKey(id))" in source
    assert "Review Local Edit" in source
    assert "localSet(backupKey(id), legacy)" in source
    assert "localRemove(storageKey(id))" in source


def test_controls_keep_accessible_compact_icon_layout():
    source = read(controller("frontend"))
    assert "var ICON_PATHS = {" in source
    assert '<svg class="mnh-code-edit-icon"' in source
    assert ".mnh-code-edit-sr{" in source
    assert 'b.setAttribute("aria-label", label)' in source
    assert 'b.setAttribute("title", label)' in source
    assert "flex-wrap:wrap" in source
    assert "@media(max-width:640px)" in source
    assert "min-height:40px" in source


def test_node_helpers_initialize_without_exposing_a_password():
    node = shutil.which("node")
    if not node:
        import pytest
        pytest.skip("Node.js is required for the controller helper check")
    path = controller("frontend").as_posix()
    harness = f"""
const fs = require("fs");
const source = fs.readFileSync({json.dumps(path)}, "utf8");
const window = {{
  location: {{ pathname: "/not-a-resource.html", hostname: "app.local", protocol: "https:", origin: "https://app.local" }},
  addEventListener() {{}}
}};
const document = {{
  readyState: "complete",
  querySelector() {{ return null; }},
  querySelectorAll() {{ return []; }},
  addEventListener() {{}}
}};
global.window = window;
global.document = document;
eval(source);
process.stdout.write(JSON.stringify({{
  version: window.MNHCodeEdit.version,
  page: window.MNHCodeEdit.pageKey(),
  api: window.MNHCodeEdit.apiBase()
}}));
"""
    result = subprocess.run([node, "-e", harness], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload == {"version": "3-cloud", "page": "not-a-resource.html", "api": "https://app.local"}
