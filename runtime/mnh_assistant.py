"""MNH STAT 8100 notebook error assistant.

Conservative, local-only IPython helper. It explains common Python/data errors
and proposes a correction without changing executed cells. The user explicitly
accepts a proposal before it is inserted as the next cell.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Optional

@dataclass
class Suggestion:
    title: str
    explanation: str
    replacement: str
    confidence: str = "Review"

_PENDING: Optional[tuple[str, str]] = None
_LAST_ORIGINAL: Optional[str] = None
_LAST_ACCEPTED: Optional[str] = None

def diagnose_exception(error, source: str = "") -> Optional[Suggestion]:
    message, name = str(error), type(error).__name__
    missing = re.search(r"No module named ['\"]([^'\"]+)['\"]", message)
    if name == "ModuleNotFoundError" and missing:
        package = missing.group(1).split(".")[0]
        return Suggestion("Install the missing package",
            f"The active MNH kernel cannot import {package}. Install it in this kernel environment, then restart the kernel if needed.",
            f"%pip install {package}", "High")
    undefined = re.search(r"name ['\"]([A-Za-z_]\w*)['\"] is not defined", message)
    if name == "NameError" and undefined:
        variable = undefined.group(1)
        imports = {"pd": "import pandas as pd", "np": "import numpy as np",
                   "plt": "import matplotlib.pyplot as plt"}
        fix = imports.get(variable, f"# Define {variable} before using it")
        return Suggestion(f"{variable} is not defined",
            "Python has not seen a definition or import for this name in the current kernel session. Check that the setup cell ran and that the name is spelled consistently.",
            fix, "High" if variable in imports else "Review")
    key = re.search(r"(?:['\"])([^'\"]+)(?:['\"])", message)
    if name == "KeyError" and key:
        column = key.group(1)
        return Suggestion("Check the column name",
            f"The requested key {column} was not found. Inspect exact column names, including spaces, capitalisation and punctuation.",
            "print(df.columns.tolist())\n# If appropriate, remove accidental leading/trailing spaces:\ndf.columns = df.columns.str.strip()", "High")
    if name == "SyntaxError":
        return Suggestion("Review Python syntax",
            "Check the reported line for a missing colon, unmatched bracket, unclosed quote, or copied character Python does not recognise.",
            "# Re-enter the affected line carefully; check quotes, brackets and colons.")
    if name == "AttributeError" and "has no attribute 'head'" in message:
        return Suggestion("Check the object type",
            "head() is available on pandas DataFrames and Series, but the current object may not be a DataFrame.",
            "type(df)\n# If df is a file path, load it first:\n# df = pd.read_csv(file_path)")
    if name == "TypeError" and ("unsupported operand type" in message or "not supported between instances" in message):
        return Suggestion("Check variable types",
            "The operation is being applied to incompatible data types. Inspect columns and convert types only when appropriate.",
            "df.dtypes\n# Example for numeric text:\n# df['column'] = pd.to_numeric(df['column'], errors='coerce')")
    return None

def _show(suggestion: Suggestion, original: str) -> None:
    global _PENDING
    _PENDING = (original, suggestion.replacement)
    try:
        from IPython.display import HTML, display
        import html
        display(HTML(
            '<div style="border:1px solid #8aa6c1;border-left:4px solid #3976a8;border-radius:8px;padding:10px 12px;margin:8px 0">'
            '<b>MNH · Code Assistant</b><br>'
            f'<b>{html.escape(suggestion.title)}</b> <span>({html.escape(suggestion.confidence)} confidence)</span>'
            f'<p>{html.escape(suggestion.explanation)}</p><p><b>Proposed correction:</b></p>'
            f'<pre style="white-space:pre-wrap;background:#f3f6f9;padding:9px;border-radius:5px">{html.escape(suggestion.replacement)}</pre>'
            '<p>Nothing has been changed. Review, then run mnh_accept() to insert as the next cell, or mnh_reject() to dismiss.</p></div>'
        ))
    except Exception:
        print(f"MNH Code Assistant: {suggestion.title}\n{suggestion.explanation}\nProposed correction:\n{suggestion.replacement}\nRun mnh_accept() or mnh_reject().")

def mnh_diagnose():
    ip = get_ipython()
    error = getattr(ip, "_mnh_last_error", None)
    if error is None:
        print("No recent cell error is available.")
        return
    suggestion = diagnose_exception(error, getattr(ip, "_mnh_last_source", ""))
    if suggestion:
        _show(suggestion, getattr(ip, "_mnh_last_source", ""))
    else:
        print("No safe automatic suggestion is available. Inspect the traceback and failing line.")

def mnh_accept():
    global _PENDING, _LAST_ORIGINAL, _LAST_ACCEPTED
    if not _PENDING:
        print("There is no pending correction to accept.")
        return
    original, replacement = _PENDING
    _LAST_ORIGINAL, _LAST_ACCEPTED = original, replacement
    get_ipython().set_next_input(replacement, replace=False)
    _PENDING = None
    print("Correction inserted as a new cell. Review before execution. Run mnh_undo() to restore the original cell text.")

def mnh_reject():
    global _PENDING
    _PENDING = None
    print("Suggestion rejected. Original cell and outputs are unchanged.")

def mnh_undo():
    global _LAST_ORIGINAL, _LAST_ACCEPTED, _PENDING
    if _LAST_ORIGINAL is None:
        print("There is no accepted correction to undo.")
        return
    get_ipython().set_next_input(_LAST_ORIGINAL, replace=False)
    _PENDING = None
    _LAST_ORIGINAL = _LAST_ACCEPTED = None
    print("Original cell text inserted as a new cell. Executed history was not erased.")

def _last_code(ip):
    try:
        return ip.history_manager.input_hist_raw[-1]
    except (AttributeError, IndexError, TypeError):
        return ""

def _post_run_cell(result):
    ip = get_ipython()
    error = getattr(result, "error_before_exec", None) or getattr(result, "error_in_exec", None)
    if error is not None:
        ip._mnh_last_error = error
        ip._mnh_last_source = _last_code(ip)
        suggestion = diagnose_exception(error, ip._mnh_last_source)
        if suggestion:
            _show(suggestion, ip._mnh_last_source)
        else:
            print("MNH Code Assistant: no safe automatic fix identified. Run mnh_diagnose() for a manual check.")
    else:
        ip._mnh_last_error = None
        ip._mnh_last_source = ""

def load_ipython_extension(ip):
    ip._mnh_last_error = None
    ip._mnh_last_source = ""
    ip.events.register("post_run_cell", _post_run_cell)
    ip.push({"mnh_diagnose": mnh_diagnose, "mnh_accept": mnh_accept,
             "mnh_reject": mnh_reject, "mnh_undo": mnh_undo})
    print("MNH Code Assistant ready · local diagnostics · review-before-accept enabled")

def unload_ipython_extension(ip):
    try:
        ip.events.unregister("post_run_cell", _post_run_cell)
    except Exception:
        pass
