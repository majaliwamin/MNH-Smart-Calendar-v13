"""Regression coverage for the shared Resources code-editing controller."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUILD = "2026.12.06-code-edit-v2"

COVERED_PAGES = (
    "alternative-python-guide-must-teaching-slides.html",
    "chi-square-test-lab.html",
    "hypothesis-testing-lab.html",
    "python-command-library.html",
    "python-jupyter-windows-setup-simulation.html",
    "python-statistical-tests-glossary.html",
    "stat-8100-biostatistics-python-workbook.html",
    "stat8100_practical_companion.html",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _controller(tree: str) -> Path:
    return ROOT / tree / "resources" / "js" / "code-edit.js"


def test_the_same_controller_is_used_by_frontend_and_static_site():
    frontend = _read(_controller("frontend"))
    site = _read(_controller("site"))
    assert frontend == site
    assert "MNHCodeEdit" in frontend
    assert 'var PASSWORD = "mnh";' in frontend
    assert 'var STORAGE_PREFIX = "mnh.codeedit.v1";' in frontend
    assert "localStorage.setItem" in frontend
    assert "contenteditable" in frontend
    assert "beforeunload" in frontend
    assert "Saved edit" in frontend
    assert "Editing enabled" in frontend
    assert "Incorrect password. Editing stays locked." in frontend
    assert "Restore the original code?" in frontend
    assert "Save Changes" in frontend
    assert "Copy Code" in frontend
    assert "Download Code" in frontend
    assert "Restore Original" in frontend


def test_controller_never_uses_native_blocking_dialogs():
    controller = _read(_controller("frontend"))
    assert re.search(r"\b(?:alert|confirm|prompt)\s*\(", controller) is None


def test_every_code_bearing_resource_page_loads_the_controller():
    for tree in ("frontend", "site"):
        for name in COVERED_PAGES:
            text = _read(ROOT / tree / "resources" / name)
            tag = f'<script src="./js/code-edit.js?v={BUILD}"></script>'
            assert text.count(tag) == 1, f"{tree}/{name} must load the controller once"


def test_page_specific_selectors_cover_each_code_rendering_style():
    controller = _read(_controller("frontend"))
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
        escaped = page.replace(".", "\\.")
        assert escaped in controller, page
        assert selector in controller, selector
    # Generated output and explained-result blocks stay outside the editor.
    assert ".c > pre:not(.o)" in controller
    assert 'pre[id^="code-"] > code' in controller


def test_builders_emit_the_controller_script():
    glossary = _read(ROOT / "scripts" / "build_statistical_glossary.py")
    companion = _read(ROOT / "scripts" / "build_stat8100_practical.py")
    assert '<script src="./js/code-edit.js?v={BUILD}"></script>' in glossary
    assert "BUILD =" in glossary
    assert "CODE_EDIT_QUERY" in companion
    assert '<script src="./js/code-edit.js?v={CODE_EDIT_QUERY}"></script>' in companion
    assert f'CODE_EDIT_QUERY = "{BUILD}"' in companion


def test_service_workers_cache_the_controller():
    frontend = _read(ROOT / "frontend" / "service-worker.js")
    site = _read(ROOT / "site" / "service-worker.js")
    assert '"/resources/js/code-edit.js"' in frontend
    assert '"./resources/js/code-edit.js"' in site


def test_app_build_identifier_is_consistent():
    config = _read(ROOT / "backend" / "app" / "config.py")
    index = _read(ROOT / "frontend" / "index.html")
    site_index = _read(ROOT / "site" / "index.html")
    site_build = json.loads(_read(ROOT / "site" / "build.json"))
    frontend_worker = _read(ROOT / "frontend" / "service-worker.js")
    site_worker = _read(ROOT / "site" / "service-worker.js")
    assert f'BUILD_ID = "{BUILD}"' in config
    assert f'window.MNH_BUILD="{BUILD}"' in index
    assert f'window.MNH_BUILD="{BUILD}"' in site_index
    assert site_build["build"] == BUILD
    assert f'const BUILD = "{BUILD}"' in frontend_worker
    assert f'const BUILD = "{BUILD}"' in site_worker


def test_normal_code_blocks_are_not_editable_until_unlocked():
    controller = _read(_controller("frontend"))
    # Nothing sets contenteditable at setup/init time; unlock is only called
    # from the successful password callback.
    assert 'element.setAttribute("contenteditable", "true")' in controller
    assert "requestPassword(function () {" in controller
    assert "unlock();" in controller
    assert '"Read-only until unlocked."' in controller
    assert '"Editing enabled. Only this code block is unlocked."' in controller


def test_blocks_have_independent_saved_state_keys():
    controller = _read(_controller("frontend"))
    assert 'var key = storageKey(pageKey(), id);' in controller
    assert 'var id = stableId(element, index, originalText, wrap);' in controller
    assert "if (element.id) return element.id;" in controller
    assert "if (pre && pre.id) return pre.id;" in controller
    assert 'return "cell-" + wrap.getAttribute("data-cell");' in controller
    assert 'return "block-" + index + "-" + hashText(originalText);' in controller
    assert "safeRemove(key);" in controller


def test_editing_restores_highlighting_and_dialog_focus():
    controller = _read(_controller("frontend"))
    assert "function rehighlight(element)" in controller
    assert 'if (typeof window.highlightCode !== "function") return;' in controller
    assert 'host.removeAttribute("data-highlighted");' in controller
    assert "element.textContent = readCode(element);" in controller
    assert "options.returnFocus = document.activeElement;" in controller
    assert "dialogNode.contains(document.activeElement)" in controller


def test_controls_wrap_and_stay_tappable_on_mobile():
    controller = _read(_controller("frontend"))
    assert "flex-wrap:wrap" in controller
    assert "@media (max-width:640px)" in controller
    assert "min-height:40px" in controller
    assert "touch-action:manipulation" in controller


def test_controls_are_icon_only_with_accessible_labels():
    controller = _read(_controller("frontend"))
    assert "var ICON_PATHS = {" in controller
    assert '<svg class="mnh-code-edit-icon"' in controller
    assert ".mnh-code-edit-sr{" in controller
    assert 'button.setAttribute("aria-label", label);' in controller
    assert 'button.setAttribute("title", label);' in controller
    assert 'makeButton("edit", "Enable Editing"' in controller
    assert 'makeButton("save", "Save Changes"' in controller
    assert 'makeButton("copy", "Copy Code"' in controller
    assert 'makeButton("download", "Download Code"' in controller
    assert 'makeButton("restore", "Restore Original"' in controller
    assert 'setBadge(badge, "lock", "Read-only", "read-only")' in controller
    assert 'setBadge(badge, "edit", "Editing", "editing")' in controller
    assert 'setBadge(badge, "check", "Saved edit", "saved")' in controller
    # Labels must not be rendered as visible button text.
    assert "button.textContent = label" not in controller


def test_node_helpers_accept_only_the_editing_password_and_preserve_text():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the controller helper check")
    controller = (_controller("frontend")).as_posix()
    harness = f"""
"use strict";
const fs = require("fs");
const code = fs.readFileSync({json.dumps(controller)}, "utf8");
const listeners = {{}};
function element(tag) {{
  return {{
    tagName: tag, nodeType: 1, childNodes: [], firstChild: null, nextSibling: null,
    attributes: {{}}, style: {{}}, id: "", className: "", textContent: "",
    setAttribute(name, value) {{ this.attributes[name] = String(value); }},
    getAttribute(name) {{ return Object.prototype.hasOwnProperty.call(this.attributes, name) ? this.attributes[name] : null; }},
    appendChild(child) {{ this.childNodes.push(child); if (!this.firstChild) this.firstChild = child; return child; }},
    addEventListener() {{}}, querySelector() {{ return null; }}, querySelectorAll() {{ return []; }},
    closest() {{ return null; }}, classList: {{ add() {{}}, remove() {{}}, toggle() {{}} }},
    focus() {{}}
  }};
}}
const storage = {{ store: {{}}, getItem(k) {{ return Object.prototype.hasOwnProperty.call(this.store, k) ? this.store[k] : null; }}, setItem(k, v) {{ this.store[k] = String(v); }}, removeItem(k) {{ delete this.store[k]; }} }};
const window = {{
  location: {{ pathname: "/resources/python-command-library.html" }},
  localStorage: storage,
  isSecureContext: true,
  setTimeout() {{ return 0; }},
  addEventListener(name, fn) {{ listeners[name] = fn; }},
  getSelection() {{ return null; }}
}};
const document = {{
  readyState: "complete",
  body: element("body"),
  head: element("head"),
  documentElement: {{ classList: {{ add() {{}}, remove() {{}} }} }},
  createElement: element,
  getElementById() {{ return null; }},
  querySelectorAll() {{ return []; }},
  addEventListener() {{}}
}};
const navigator = {{}};
global.window = window;
global.document = document;
Object.defineProperty(global, "navigator", {{ value: navigator, configurable: true }});
eval(code);
const api = window.MNHCodeEdit;
const textNode = {{ nodeType: 3, nodeValue: "line one\\nline two" }};
const br = {{ nodeType: 1, nodeName: "BR", firstChild: null, nextSibling: null }};
const divText = {{ nodeType: 3, nodeValue: "tail" }};
const div = {{ nodeType: 1, nodeName: "DIV", firstChild: divText, nextSibling: null }};
textNode.nextSibling = br;
br.nextSibling = div;
const root = {{ firstChild: textNode }};
const result = {{
  correct: api.acceptsPassword("mnh"),
  spaced: api.acceptsPassword("  MNH  "),
  wrong: api.acceptsPassword("wrong"),
  empty: api.acceptsPassword(""),
  key: api.storageKey("page.html", "code-1"),
  text: api.collectText(root),
  hasHelpers: typeof api.collectText === "function" && typeof api.storageKey === "function"
}};
process.stdout.write(JSON.stringify(result));
"""
    completed = subprocess.run(
        [node, "-e", harness],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["correct"] is True
    assert result["spaced"] is True
    assert result["wrong"] is False
    assert result["empty"] is False
    assert result["key"] == "mnh.codeedit.v1:page.html:code-1"
    assert result["text"] == "line one\nline two\ntail\n"
    assert result["hasHelpers"] is True
