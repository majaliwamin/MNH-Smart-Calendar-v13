#!/usr/bin/env python3
"""Publish authentic, user-visible outputs from the executed STAT 8100 notebook.

Only saved Jupyter display_data/execute_result text/plain and image/png payloads
are exported. Notebook JavaScript, input code, and arbitrary HTML are excluded.
"""
from __future__ import annotations

import ast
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


def _is_machine_dump(value: str) -> bool:
    value = value.strip()
    if not value or value.lower().startswith(("progress:", "mnh_verified_results_json:")):
        return True
    if re.match(r"^(?:Traceback \(most recent call last\)|(?:NameError|TypeError|ValueError|KeyError|SyntaxError):)", value):
        return True
    if value.startswith(("{", "[")) and re.search(r"""["'][A-Za-z_][\w ]*["']\s*:""", value):
        return True
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        parsed = None
    else:
        if isinstance(parsed, (dict, list, tuple, set)):
            return True
    lines = [line.strip() for line in value.splitlines() if line.strip()]
    code_pattern = re.compile(
        r"^(?:import\s+\w|from\s+[\w.]+\s+import\b|def\s+\w+\s*\(|"
        r"class\s+\w+|for\s+.+\s+in\s+|while\s+.+:|if\s+.+:|elif\s+.+:|"
        r"else:|return\b|print\s*\(|(?:plt|sns|pd|np)\.[A-Za-z_]\w*\s*\()",
        re.IGNORECASE,
    )
    code_lines = sum(bool(code_pattern.match(line)) for line in lines)
    return bool(code_lines and code_lines >= max(1, (len(lines) + 1) // 2))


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
                if text and not _is_machine_dump(text):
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
                # Exception traces are not learner-facing statistical results.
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
            elif plain and not _is_machine_dump(plain):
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
