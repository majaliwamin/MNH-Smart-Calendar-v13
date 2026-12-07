"""Canonical multi-file CSV picker used across MNH teaching resources.

The snippet is displayed, copied and exported as a Jupyter cell. It is never
executed by the build scripts: a tkinter dialog cannot run in a headless build.

CSV files are read with keep_default_na=False because the teaching data uses
"None" as a real education category; pandas' default NA list would otherwise
silently turn those participants into missing values.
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

files = filedialog.askopenfilenames(
    parent=root,
    title="Select one or more CSV files",
    filetypes=[("CSV files", "*.csv")]
)

root.attributes("-topmost", False)
root.destroy()

if files:
    dataframes = {}
    for file in files:
        selected_file_name = os.path.basename(file)
        link = os.path.relpath(file).replace("\\", "/")
        key = selected_file_name
        duplicate_number = 2
        while key in dataframes:
            key = f"{selected_file_name} ({duplicate_number})"
            duplicate_number += 1
        display(HTML(
            f'File selected in this cell: '
            f'<a href="{link}" style="color:#1b8a3a;font-weight:700;text-decoration:none;">{selected_file_name}</a>'
        ))
        dataframes[key] = pd.read_csv(file, keep_default_na=False)
        display(dataframes[key].head())
    first_file = next(iter(dataframes))
    df = dataframes[first_file]
    print(f"Loaded {len(dataframes)} CSV file(s). df is {first_file}; use dataframes[name] for every selected table.")
else:
    dataframes = {}
    df = None
    print("No file selected.")'''


def html_code() -> str:
    """Return the snippet escaped for embedding in a <code> element."""
    return html.escape(CODE, quote=False)
