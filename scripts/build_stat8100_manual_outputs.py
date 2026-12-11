#!/usr/bin/env python3
"""Publish authentic, user-visible outputs from the executed STAT 8100 notebook.

Only saved Jupyter display_data/execute_result text/plain and image/png payloads
are exported. Notebook JavaScript, input code, and arbitrary HTML are excluded.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "frontend/resources/stat8100_biostatistics_epidemiology_practical.ipynb"
FRONTEND_OUTPUT = ROOT / "frontend/resources/stat8100_anc_manual_outputs.json"
SITE_OUTPUT = ROOT / "site/resources/stat8100_anc_manual_outputs.json"


def _text(value):
    return "".join(value) if isinstance(value, list) else str(value or "")


def build():
    notebook_bytes = NOTEBOOK.read_bytes()
    notebook = json.loads(notebook_bytes)
    questions = {}
    current = None
    for cell in notebook.get("cells", []):
        source = _text(cell.get("source"))
        if cell.get("cell_type") == "markdown":
            match = re.search(r"^##\s+Q(10|[1-9])\b", source, re.MULTILINE)
            if match:
                current = "Q" + match.group(1)
                questions.setdefault(current, [])
            continue
        if current is None or cell.get("cell_type") != "code":
            continue
        execution_count = cell.get("execution_count")
        for output in cell.get("outputs", []):
            output_type = output.get("output_type")
            if output_type == "stream":
                text = _text(output.get("text")).strip()
                if text:
                    name = output.get("name") or "stdout"
                    label = "JupyterLab stderr output" if name == "stderr" else "JupyterLab output"
                    signature = hashlib.sha256((name + "\n" + text).encode("utf-8")).hexdigest()
                    if not any(item.get("_signature") == signature for item in questions[current]):
                        questions[current].append({
                            "kind": "text",
                            "title": label,
                            "text": text,
                            "execution_count": execution_count,
                            "_signature": signature,
                        })
                continue
            if output_type == "error":
                parts = [str(output.get("ename") or "").strip(), str(output.get("evalue") or "").strip()]
                tb = output.get("traceback")
                if isinstance(tb, list) and tb:
                    parts.append("\n".join(str(x) for x in tb))
                text = "\n".join([part for part in parts if part]).strip()
                if text:
                    signature = hashlib.sha256(("error\n" + text).encode("utf-8")).hexdigest()
                    if not any(item.get("_signature") == signature for item in questions[current]):
                        questions[current].append({
                            "kind": "text",
                            "title": "JupyterLab error output",
                            "text": text,
                            "execution_count": execution_count,
                            "_signature": signature,
                        })
                continue
            if output_type not in {"display_data", "execute_result"}:
                continue
            data = output.get("data") or {}
            plain = _text(data.get("text/plain")).strip()
            png = data.get("image/png")
            if isinstance(png, list):
                png = "".join(png)
            if png:
                signature = hashlib.sha256(str(png).encode("ascii")).hexdigest()
                if not any(item.get("_signature") == signature for item in questions[current]):
                    questions[current].append({
                        "kind": "image",
                        "title": plain.splitlines()[0][:160] if plain else "JupyterLab figure",
                        "data": "data:image/png;base64," + str(png),
                        "execution_count": execution_count,
                        "_signature": signature,
                    })
            elif plain:
                signature = hashlib.sha256(plain.encode("utf-8")).hexdigest()
                if not any(item.get("_signature") == signature for item in questions[current]):
                    questions[current].append({
                        "kind": "text",
                        "title": "JupyterLab output",
                        "text": plain,
                        "execution_count": execution_count,
                        "_signature": signature,
                    })
    for items in questions.values():
        for item in items:
            item.pop("_signature", None)
    payload = {
        "schema_version": 1,
        "source": "executed_jupyter_notebook",
        "source_notebook": NOTEBOOK.relative_to(ROOT).as_posix(),
        "source_notebook_blob_sha": hashlib.sha1(b"blob " + str(len(notebook_bytes)).encode("ascii") + b"\0" + notebook_bytes).hexdigest(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "questions": questions,
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
    FRONTEND_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    SITE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    FRONTEND_OUTPUT.write_text(encoded, encoding="utf-8")
    SITE_OUTPUT.write_text(encoded, encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = build()
    print("Published JupyterLab outputs for " + ", ".join(result["questions"]))
    print("Output item counts: " + ", ".join(
        f"{question}={len(items)}" for question, items in result["questions"].items()
    ))
