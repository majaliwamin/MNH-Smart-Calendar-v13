"""Canonical multi-file CSV picker used across MNH teaching resources.

The snippet is displayed, copied and exported as a Jupyter cell.  It is never
executed by the build scripts: a tkinter dialog cannot run in a headless build.
"""

from __future__ import annotations

import html

CODE = r'''import os
import pandas as pd
import tkinter as tk
from tkinter import filedialog
from IPython.display import HTML, display

root = tk.Tk()
root.withdraw()
root.attributes("-topmost", True)
root.update()

file = filedialog.askopenfilename(
    parent=root,
    title="Select a CSV file",
    filetypes=[("CSV files", "*.csv")]
)

root.attributes("-topmost", False)
root.destroy()

if file:
    selected_file_name = os.path.basename(file)
    link = os.path.relpath(file).replace("\\", "/")
    display(HTML(
        f'File selected in this cell: '
        f'<a href="{link}" style="color:#1b8a3a;font-weight:700;text-decoration:none;">{selected_file_name}</a>'
    ))
    df = pd.read_csv(file)
    display(df.head())
    print(f"Loaded 1 CSV file: {selected_file_name}. df now holds this table.")
else:
    print("No file selected.")'''


def html_code() -> str:
    """Return the snippet escaped for embedding in a <code> element."""
    return html.escape(CODE, quote=False)
