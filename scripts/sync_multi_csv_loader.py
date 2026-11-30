"""Propagate the canonical multi-CSV loader into every teaching resource.

Only frontend files are edited directly.  The matching ``site/`` files are
regenerated with relative asset paths so the same lesson works on GitHub Pages.
"""

from __future__ import annotations

import re
from pathlib import Path

from multi_csv_loader import CODE, html_code

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend" / "resources"
SITE = ROOT / "site" / "resources"

TARGETS = (
    "python-jupyter-windows-setup-simulation.html",
    "python-command-library.html",
    "hypothesis-testing-lab.html",
    "chi-square-test-lab.html",
    "stat8100_practical_companion.html",
)
NOTEBOOK = "stat8100_biostatistics_epidemiology_practical.ipynb"

SITE_REPLACEMENTS = (
    ('src="/js/', 'src="../js/'),
    ('href="/js/', 'href="../js/'),
    ('src="/vendor/', 'src="../vendor/'),
    ('href="/vendor/', 'href="../vendor/'),
    ('fetch("/resources/data/', 'fetch("./data/'),
)


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one match, found {count}")
    return text.replace(old, new)


def _replace_once_or_done(text: str, old: str, new: str, label: str) -> str:
    # Check the completed state first: some replacements contain ``old`` as a
    # prefix, so counting ``old`` after a successful patch would append it again.
    if new in text:
        return text
    count = text.count(old)
    if count == 1:
        return text.replace(old, new)
    raise RuntimeError(f"{label}: expected one match or an already-patched string, found {count}")


def _replace_from_any(text: str, olds: tuple[str, ...], new: str, label: str) -> str:
    found = [old for old in olds if old in text]
    if found:
        for old in found:
            text = text.replace(old, new)
        return text
    if new in text:
        return text
    raise RuntimeError(f"{label}: none of the expected strings were present")


def _set_marked_block(text: str, name: str, block: str, anchor: str) -> str:
    nl = _newline(text)
    block = block.replace("\n", nl)
    start = f"<!-- MNH_{name}_START -->"
    end = f"<!-- MNH_{name}_END -->"
    if start in text and end in text:
        first = text.index(start)
        last = text.index(end) + len(end)
        return text[:first] + block + text[last:]
    position = text.index(anchor)
    return text[:position] + block + text[position:]


def _patch_setup_simulation(text: str) -> str:
    nl = _newline(text)
    escaped = html_code().replace("\n", nl)
    pattern = re.compile(r'<code id="cmd-csv-selector">(.*?)</code>', re.S)
    text, count = pattern.subn(lambda _m: f'<code id="cmd-csv-selector">{escaped}</code>', text)
    if count != 1:
        raise RuntimeError(f"cmd-csv-selector: expected one match, found {count}")

    replacements = (
        (
            '<h2>Read a CSV file using the graphical file selector</h2><p class="phase-lead">You will browse to your file with a Windows dialog. You do not need to know or type the file path.</p>',
            '<h2>Read one or more CSV files using the graphical file selector</h2><p class="phase-lead">You can browse to several CSV files at once with a Windows dialog. You do not need to know or type the file paths.</p>',
        ),
        (
            '<div class="illus" aria-label="Expected notebook output showing the selected CSV file name in green">',
            '<div class="illus" aria-label="Expected notebook output showing each selected CSV file name in green">',
        ),
        (
            '<div class="illus-title">Expected output — green, clickable file name under this cell</div>',
            '<div class="illus-title">Expected output — green, clickable file names and first rows for every selected file</div>',
        ),
        (
            '<div class="nb-out">[first five rows of bp_paired.csv appear here]</div>',
            '<div class="nb-out">[first five rows of bp_paired.csv appear here]</div><div class="nb-out">Loaded 2 CSV file(s). df is bp_paired.csv; use dataframes[name] for every selected table.</div>',
        ),
        (
            '<li>The cell shows <span class="file">File selected in this cell: </span> with the file name in green and clickable, without an underline, for example <a href="#" style="color:#1b8a3a;font-weight:700;text-decoration:none;">bp_paired.csv</a>, then the first five rows.</li>',
            '<li>The cell repeats <span class="file">File selected in this cell: </span> with each file name in green and clickable, without an underline, for example <a href="#" style="color:#1b8a3a;font-weight:700;text-decoration:none;">bp_paired.csv</a>, then the first five rows of that file. The final line reports how many files loaded.</li>',
        ),
        (
            '<li><strong>selected_file_name</strong> stores the name of the CSV file chosen in this cell.</li>',
            '<li><strong>selected_file_name</strong> stores the name of each CSV file chosen in this cell.</li>',
        ),
        (
            '<li><strong>askopenfilename()</strong> lets you browse and select a file; no typing is needed.</li>',
            '<li><strong>askopenfilenames()</strong> lets you browse and select one or several files; no typing is needed.</li>',
        ),
        (
            '<li><strong>pd.read_csv()</strong> reads the selected CSV dataset.</li>',
            '<li><strong>pd.read_csv()</strong> reads every selected CSV file inside the loop.</li>',
        ),
        (
            '<li><strong>df</strong> is the DataFrame that now holds your data.</li>',
            '<li><strong>dataframes</strong> holds every selected table by file name; <strong>df</strong> is the first selected table so earlier examples continue to work.</li>',
        ),
        (
            '<li><strong>display(df.head())</strong> shows the first five rows.</li>',
            '<li><strong>display(dataframes[key].head())</strong> shows the first five rows of each selected file.</li>',
        ),
        (
            '<div class="illus" aria-label="Illustration of Windows Select your CSV file dialog">',
            '<div class="illus" aria-label="Illustration of Windows Select one or more CSV files dialog">',
        ),
        (
            'or click <strong>Select your CSV file</strong> on the Windows taskbar',
            'or click <strong>Select one or more CSV files</strong> on the Windows taskbar',
        ),
        (
            '<strong>Select your CSV file</strong>',
            '<strong>Select one or more CSV files</strong>',
        ),
        (
            '<main><div class="file-row">bp_paired.csv</div></main>',
            '<main><div class="file-row">bp_paired.csv</div><div class="file-row">anc_cohort.csv</div><div class="file-row">postpartum_survival.csv</div></main>',
        ),
        (
            'If you see <span class="file">No file selected.</span>, run the cell again and click <strong>Open</strong> after choosing the CSV file.',
            'If you see <span class="file">No file selected.</span>, run the cell again and click <strong>Open</strong> after choosing one or more CSV files.',
        ),
    )
    text = _replace_from_any(
        text,
        (
            '<li>Click the CSV file, then click <strong>Open</strong>.</li>',
            '<li>Select one CSV file, or hold Ctrl (Windows) or Shift (Mac) and click several CSV files, then click <strong>Open</strong>.</li>',
        ),
        '<li>Ctrl-click (Windows), Command-click (Mac) or Shift-click to select several CSV files, or choose one file, then click <strong>Open</strong>.</li>',
        "setup simulation multi-select instructions",
    )
    for old, new in replacements:
        text = _replace_once_or_done(text, old, new, "setup simulation")
    return text


def _library_block() -> str:
    return f"""<!-- MNH_MULTI_CSV_LOADER_START -->
<div class="c" data-exec-type="notebook" data-py="1" id="multi-csv-card"><div class="t"><span>Select one or more CSV files with the graphical file selector</span><button aria-label="Copy code: Select one or more CSV files with the graphical file selector" onclick="cp(this)" title="Copy code" type="button">📋 Copy</button><span aria-label="Execution location: NOTEBOOK CELL" class="exec-badge exec-notebook">NOTEBOOK CELL</span></div><div class="m">Use this cell wherever a notebook needs to load your own CSV files. Ctrl-click or Shift-click to select several files; <code>dataframes</code> holds every selected table and <code>df</code> is the first selected table for earlier examples.</div><pre><code id="multi-csv-loader">{html_code()}</code></pre></div>
<!-- MNH_MULTI_CSV_LOADER_END -->"""


def _hypothesis_block() -> str:
    return f"""<!-- MNH_MULTI_CSV_LOADER_START -->
    <h3>Load your own CSV files — multiple selection</h3>
    <p class="muted">Use this same cell in any hypothesis-testing notebook that needs your own data. Ctrl-click or Shift-click to select several files; <code>dataframes</code> holds every table and <code>df</code> is the first selected table.</p>
    <div class="code-wrap"><div class="code-head">JupyterLab cell · one or more CSV files · tkinter + pandas</div><pre><code id="multi-csv-loader">{html_code()}</code></pre></div>
    <!-- MNH_MULTI_CSV_LOADER_END -->"""


def _chi_square_block() -> str:
    return f"""<!-- MNH_MULTI_CSV_LOADER_START -->
   <h3>Load your own CSV files — multiple selection</h3>
   <p class="muted">Use this same cell in any chi-square notebook that needs your own data. Ctrl-click or Shift-click to select several files; <code>dataframes</code> holds every table and <code>df</code> is the first selected table.</p>
   <div class="code-wrap"><div class="code-head"><span>JupyterLab cell · one or more CSV files · tkinter + pandas</span><span class="tools"><button type="button" data-copy-target="multi-csv-loader">Copy</button><button type="button" data-export-target="multi-csv-loader" data-export-name="multi_csv_loader.py">Export</button></span></div><pre><code id="multi-csv-loader">{html_code()}</code></pre></div>
   <!-- MNH_MULTI_CSV_LOADER_END -->"""


def _build_static(text: str) -> str:
    for old, new in SITE_REPLACEMENTS:
        text = text.replace(old, new)
    return text


def main() -> None:
    setup = _patch_setup_simulation((FRONTEND / TARGETS[0]).read_text(encoding="utf-8", newline=""))
    (FRONTEND / TARGETS[0]).write_text(setup, encoding="utf-8", newline="")

    library = (FRONTEND / TARGETS[1]).read_text(encoding="utf-8", newline="")
    library = _set_marked_block(
        library, "MULTI_CSV_LOADER", _library_block(),
        '<section class="s" id="book6"',
    )
    (FRONTEND / TARGETS[1]).write_text(library, encoding="utf-8", newline="")

    hypothesis = (FRONTEND / TARGETS[2]).read_text(encoding="utf-8", newline="")
    hypothesis = _set_marked_block(
        hypothesis, "MULTI_CSV_LOADER", _hypothesis_block(),
        '<h3>Same research example, computational reproduction</h3>',
    )
    (FRONTEND / TARGETS[2]).write_text(hypothesis, encoding="utf-8", newline="")

    chi = (FRONTEND / TARGETS[3]).read_text(encoding="utf-8", newline="")
    chi = _set_marked_block(
        chi, "MULTI_CSV_LOADER", _chi_square_block(),
        '<h3>Independence test with SciPy</h3>',
    )
    (FRONTEND / TARGETS[3]).write_text(chi, encoding="utf-8", newline="")

    for name in TARGETS:
        source = (FRONTEND / name).read_text(encoding="utf-8", newline="")
        (SITE / name).write_text(_build_static(source), encoding="utf-8", newline="")

    notebook = (FRONTEND / NOTEBOOK).read_text(encoding="utf-8", newline="")
    (SITE / NOTEBOOK).write_text(
        notebook.replace("\r\n", "\n").replace("\r", "\n"),
        encoding="utf-8",
        newline="\n",
    )

    compile(CODE, "multi_csv_loader.py", "exec")
    print(f"Synced multi-CSV loader into {len(TARGETS)} teaching resources and their static mirrors.")


if __name__ == "__main__":
    main()
