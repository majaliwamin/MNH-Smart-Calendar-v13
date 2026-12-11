"""Checks for the top-bar install popup across served and static copies."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(*parts: str) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8", newline="")


def test_install_trigger_is_in_every_top_bar():
    for base in ("frontend", "site"):
        parts = ("index.html",) if not base else (base, "index.html")
        html = _read(*parts)
        assert 'id="mnh-install-trigger"' in html
        assert 'aria-label="Install MNH Calendar"' in html
        assert 'aria-controls="mnh-first-open-gate"' in html
        assert 'document.getElementById("mnh-install-trigger")' in html
        assert 'installTrigger.addEventListener("click"' in html
        assert "userClosed=false;" in html
        assert "openInstallChoice();" in html
        assert 'classList.add("mnh-gate-open","mnh-install-gate-user-open")' in html
        assert 'classList.remove("mnh-gate-open","mnh-install-gate-user-open")' in html


def test_static_install_popup_is_not_suppressed_by_read_only_mode():
    import re

    html = _read("site", "index.html")
    match = re.search(r'window\\.MNH_PREVIOUS_BUILD="([^"]+)"', html)
    assert match, "static asset build marker missing from site index"
    static_build = match.group(1)
    assert "if (window.MNH_STATIC_MODE) { return; }" not in html
    assert "installTrigger.addEventListener(\"click\"" in html
    assert f'./css/static-mode.css?v={static_build}' in html
    assert f'./js/static-mode-ui.js?v={static_build}' in html

    static_ui = _read("site", "js", "static-mode-ui.js")
    assert "function gateOpenedByUser()" in static_ui
    assert 'classList.contains("mnh-install-gate-user-open")' in static_ui
    assert "if (gateOpenedByUser()) return;" in static_ui

    static_css = _read("site", "css", "static-mode.css").replace("\r\n", "\n")
    assert "html:not(.mnh-install-gate-user-open) #mnh-first-open-gate" in static_css
    assert "\n#mnh-first-open-gate { display: none !important; }" not in static_css


def test_root_entry_redirects_to_static_app():
    assert "Continue to the updated MNH Smart Calendar" in _read("index.html")
    assert "./site/" in _read("index.html")
