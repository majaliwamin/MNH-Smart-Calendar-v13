"""Checks for the shared multiple-file CSV loader in every teaching resource."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
RESOURCE_NAMES = (
    "python-jupyter-windows-setup-simulation.html",
    "python-command-library.html",
    "hypothesis-testing-lab.html",
    "chi-square-test-lab.html",
)


def _canonical_code():
    sys.path.insert(0, str(SCRIPTS))
    from multi_csv_loader import CODE

    compile(CODE, "multi_csv_loader.py", "exec")
    return CODE


def _normalise(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _embedded_code(markup: str, code_id: str) -> str:
    match = re.search(
        rf'<code[^>]*id="{re.escape(code_id)}"[^>]*>(.*?)</code>', markup, re.S
    )
    assert match, f"missing code element {code_id}"
    return _normalise(html.unescape(match.group(1))).strip("\n")


def test_canonical_loader_supports_multiple_files_and_clickable_links():
    code = _canonical_code()
    assert "filedialog.askopenfilenames(" in code
    assert "files = filedialog.askopenfilenames(" in code
    assert "for file in files:" in code
    assert "dataframes[key] = pd.read_csv(file, keep_default_na=False)" in code
    assert "display(dataframes[key].head())" in code
    assert 'style="color:#1b8a3a;font-weight:700;text-decoration:none;"' in code
    assert "filedialog.askopenfilename(" not in code


def test_loader_is_duplicated_in_every_data_loading_resource_and_static_mirror():
    code = _canonical_code()
    for name in RESOURCE_NAMES:
        code_id = "cmd-csv-selector" if name.startswith("python-jupyter") else "multi-csv-loader"
        for base in ("frontend", "site"):
            path = ROOT / base / "resources" / name
            markup = path.read_text(encoding="utf-8", newline="")
            assert _embedded_code(markup, code_id) == code.strip("\n"), path
            assert "filedialog.askopenfilename(" not in markup, path
            assert "Select one or more CSV files" in markup, path
            assert "dataframes" in markup, path


def test_data_loading_tabs_explain_multiple_selection():
    for name in RESOURCE_NAMES:
        frontend = (ROOT / "frontend" / "resources" / name).read_text(
            encoding="utf-8", newline=""
        )
        site = (ROOT / "site" / "resources" / name).read_text(encoding="utf-8", newline="")
        for markup in (frontend, site):
            assert "Ctrl-click" in markup
            assert "Shift-click" in markup
            assert "one or more csv files" in markup.lower()


def test_setup_illustration_reports_the_loaded_files_only_once():
    marker = "Loaded 2 CSV file(s). df is bp_paired.csv; use dataframes[name] for every selected table."
    for base in ("frontend", "site"):
        markup = (ROOT / base / "resources" /
                  "python-jupyter-windows-setup-simulation.html").read_text(
            encoding="utf-8", newline=""
        )
        assert markup.count(marker) == 1, base


def test_static_loader_mirrors_keep_relative_asset_paths():
    for name in RESOURCE_NAMES:
        markup = (ROOT / "site" / "resources" / name).read_text(
            encoding="utf-8", newline=""
        )
        assert not re.search(r'(?:src|href)="/', markup), name
        assert 'fetch("/resources/' not in markup, name


def test_stat8100_notebook_uses_the_combined_browser_upload_cell():
    name = "stat8100_biostatistics_epidemiology_practical.ipynb"
    for base in ("frontend", "site"):
        notebook = (ROOT / base / "resources" / name).read_text(
            encoding="utf-8", newline=""
        )
        assert "widgets.FileUpload" in notebook, base
        assert "register_uploaded_files" in notebook, base
        assert "Initialise and upload datasets" in notebook, base
        # The browser widget stays the primary control. A desktop file dialog is
        # allowed only as a guarded fallback for local/headless kernels, so it
        # must never replace the widget or be required on a remote server.
        assert "This is expected in remote or headless kernels" in notebook, base
        assert "def upload_data(" in notebook, base
        assert "Load your own CSV file" not in notebook, base
