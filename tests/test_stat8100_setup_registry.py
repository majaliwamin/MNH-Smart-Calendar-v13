"""Focused tests for the reusable setup, registry, uploader and question codes.

These complement ``test_stat8100_practical.py``: the larger file proves the
generated notebook is byte-for-byte reproducible, while this file exercises the
registry, adaptive uploader and question-code normalisation directly.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "frontend" / "resources" / "samples"


def _setup(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from stat8100_code_cells import CODE

    # MNH_DATA_DIR makes the optional auto-discovery load the bundled samples,
    # matching the offline notebook workflow without opening a picker.
    monkeypatch.setenv("MNH_DATA_DIR", str(SAMPLES))
    monkeypatch.chdir(tmp_path)
    namespace = {"__name__": "__main__"}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(CODE["setup"], "cell:setup", "exec"), namespace)
    return namespace


def test_dataset_isolation_survives_active_dataset_changes(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    anc = pd.DataFrame({"id": ["A1", "A2"], "birthweight": [2500, 3200]})
    survival = pd.DataFrame({"id": ["P1", "P2"], "time_days": [10, 20],
                             "readmitted": [0, 1]})
    ns["register_dataset"]("anc_cohort", anc, replace=True)
    ns["register_dataset"]("postpartum_survival", survival, replace=True)

    ns["set_active"]("postpartum_survival")
    assert ns["require_data"]("anc_cohort").equals(anc)
    assert ns["require_data"]("postpartum_survival").equals(survival)
    assert ns["require_data"]("anc").equals(anc)
    assert ns["require_data"]("surv").equals(survival)

    ns["set_active"]("anc_cohort")
    assert ns["require_data"]("postpartum_survival").equals(survival)
    assert ns["require_data"]("anc_cohort").equals(anc)

    with pytest.raises(RuntimeError) as raised:
        ns["require_data"]("not_uploaded")
    message = str(raised.value)
    assert "not_uploaded" in message
    assert "anc_cohort" in message


def test_question_code_normalisation_keeps_subquestions_distinct(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    norm = ns["normalise_question_code"]
    assert norm("Q9(c)") == norm("Q9c") == norm("Q9_c") == "Q9c"
    assert norm("Q1(a)") == norm("Q1a") == norm("Q1_a") == "Q1a"
    assert norm("Q10") == "Q10"
    assert norm("Q9a") != norm("Q9b") != norm("Q9c")
    assert norm("Q1") != norm("Q10")
    assert norm("Audit") == "Audit"


def test_results_and_progress_do_not_duplicate_equivalent_codes(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    ns["record"]("Q9(c)", {"test": "successful"})
    ns["record"]("Q9_c", {"test": "updated"})
    assert list(ns["RESULTS"]) == ["Q9c"]
    assert ns["get_result"]("Q9c") == {"test": "updated"}
    assert ns["get_result"]("Q9_c") == {"test": "updated"}

    ns["mark_done"]("Q9c")
    assert "Q9c" in ns["PROGRESS"] and "Q9" in ns["PROGRESS"]
    ns["mark_done"]("Q9c")
    assert "Q9c" in ns["PROGRESS"]
    ns["mark_pending"]("Q9c")
    assert "Q9c" not in ns["PROGRESS"] and "Q9" not in ns["PROGRESS"]

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        ns["show_progress"]()
    assert "0/10 questions covered" in buffer.getvalue()


def test_set_questions_changes_progress_scope_without_touching_results(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    ns["record"]("Q3b", {"x": 1})
    assert ns["set_questions"](["Q1", "Q3", "Q3(b)", "Q9"]) == ["Q1", "Q3", "Q9"]
    assert ns["QUESTION_IDS"] == ["Q1", "Q3", "Q9"]
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        ns["show_progress"]()
    assert "0/3 questions covered" in buffer.getvalue()
    assert ns["get_result"]("Q3b") == {"x": 1}


def test_require_columns_names_dataset_missing_and_available_columns(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    assert ns["require_columns"](
        "anc_cohort",
        ["birthweight", "gest_age", "bmi", "iptp3", "anc_visits"],
    ) is ns["anc"]
    with pytest.raises(KeyError) as raised:
        ns["require_columns"]("anc_cohort", ["birthweight", "not_a_column"])
    message = str(raised.value)
    assert "anc_cohort" in message
    assert "not_a_column" in message
    assert "birthweight" in message
    assert "postpartum_survival" not in message


def test_load_data_handles_multiple_formats_and_reports_failures(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    first = tmp_path / "first.csv"
    first.write_text("id,value\nA,1\nB,2\n", encoding="utf-8")
    second = tmp_path / "second.csv"
    second.write_text("id,group\nC,x\nD,y\nE,z\n", encoding="utf-8")
    excel = tmp_path / "third.xlsx"
    pd.DataFrame({"id": ["F", "G"], "value": [3, 4]}).to_excel(excel, index=False)
    invalid = tmp_path / "bad.txt"
    invalid.write_text("not a supported table", encoding="utf-8")

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        loaded = ns["load_data"]([first, second, excel, invalid], preview=False)
    assert set(loaded) == {"first", "second", "third"}
    assert ns["require_data"]("first").shape == (2, 2)
    assert ns["require_data"]("second").shape == (3, 2)
    assert ns["require_data"]("third").shape == (2, 2)
    output = buffer.getvalue()
    assert "Loaded 3 file(s)" in output
    assert "Failed 1 file(s)" in output
    assert "UnsupportedDatasetFormat" in output

    # A second file with the same basename gets a new registry name rather than
    # overwriting the first table.
    duplicate_dir = tmp_path / "other"
    duplicate_dir.mkdir()
    duplicate = duplicate_dir / "first.csv"
    duplicate.write_text("id,value\nZ,9\n", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        ns["load_data"](duplicate, preview=False)
    assert ns["require_data"]("first").shape == (2, 2)
    assert ns["require_data"]("first_2").shape == (1, 2)


def test_registry_metadata_summary_and_remove_are_independent(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    meta = ns["DATASET_METADATA"]
    assert meta["anc"]["rows"] == 400
    assert meta["anc"]["columns"] == 14
    assert meta["anc"]["canonical"] == "anc_cohort"
    assert meta["anc"]["column_names"][:2] == ["id", "facility_type"]
    assert Path(meta["anc"]["source"]).name == "anc_cohort.csv"
    assert "registered_at" in meta["anc"]

    summary = ns["dataset_summary"]("anc_cohort")
    assert summary["shape"] == (400, 14)
    assert summary["missing_cells"] == 46

    assert ns["remove_data"]("bp_paired") is True
    assert "bp" not in ns["DATASETS"]
    assert "bp" not in ns["DATASET_METADATA"]
    assert ns["require_data"]("anc_cohort").shape == (400, 14)
    with pytest.raises(RuntimeError):
        ns["require_data"]("bp_paired")


def test_uploader_cancel_missing_mechanism_and_direct_path(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    ns["_IN_NOTEBOOK"] = False

    # Cancelled selection must not modify the registry.
    monkeypatch.setitem(ns, "_tk_pick_files", lambda: [])
    ns["detect_notebook_environment"] = lambda: "terminal"
    before = sorted(ns["DATASETS"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = ns["upload_data"]()
    assert result == {}
    assert "No file selected" in buffer.getvalue()
    assert sorted(ns["DATASETS"]) == before

    # No widget and no desktop dialog: a clear error points at direct paths.
    def unavailable():
        raise ns["UploadUnavailable"]("no desktop dialog")

    monkeypatch.setitem(ns, "_tk_pick_files", unavailable)
    with pytest.raises(ns["UploadUnavailable"]) as raised:
        ns["upload_data"]()
    assert "load_data('path/to/file.csv')" in str(raised.value)

    # Direct path loading is the universal fallback.
    path = tmp_path / "direct.csv"
    path.write_text("id,value\nX,1\n", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        loaded = ns["load_data"](path, preview=False)
    assert "direct" in loaded


def test_in_memory_upload_registers_valid_files_and_reports_invalid_ones(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    items = [
        {"name": "valid.csv", "content": b"id,value\nA,1\nB,2\n"},
        {"name": "empty.csv", "content": b"id,value\n"},
        {"name": "bad.txt", "content": b"not a table"},
    ]
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        loaded = ns["_process_uploaded_items"](items, preview=False)
    assert list(loaded) == ["valid"]
    assert ns["require_data"]("valid").shape == (2, 2)
    output = buffer.getvalue()
    assert "Uploaded 1 file(s)" in output
    assert "Failed 2 file(s)" in output
    assert "DatasetValidationError" in output
    assert "bad.txt" in output
    # A failed file must not register a partial or empty dataset.
    assert "empty" not in ns["DATASETS"]
    assert "bad" not in ns["DATASETS"]

    before = sorted(ns["DATASETS"])
    with contextlib.redirect_stdout(io.StringIO()):
        assert ns["_process_uploaded_items"]([], preview=False) == {}
    assert sorted(ns["DATASETS"]) == before


def test_missing_parquet_engine_gives_install_instruction(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    path = tmp_path / "data.parquet"
    path.write_bytes(b"PAR1")

    def unavailable(*_args, **_kwargs):
        raise ImportError("pyarrow is not installed")

    monkeypatch.setattr(ns["pd"], "read_parquet", unavailable)
    with pytest.raises(ns["DatasetValidationError"]) as raised:
        ns["read_dataset"](path)
    assert "pip install pyarrow" in str(raised.value)


def test_missing_ipywidgets_gives_install_instruction(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    monkeypatch.setitem(sys.modules, "ipywidgets", None)
    with pytest.raises(ns["UploadUnavailable"]) as raised:
        ns["_display_widget_uploader"]()
    assert "pip install ipywidgets" in str(raised.value)


def test_export_results_is_strict_json_without_nan(monkeypatch, tmp_path):
    ns = _setup(monkeypatch, tmp_path)
    ns["record"]("Q1a", {"finite": 1.5, "missing": float("nan"),
                         "infinite": float("inf")})
    target = tmp_path / "nested" / "results.json"
    with contextlib.redirect_stdout(io.StringIO()):
        written = ns["export_results"](target)
    assert written == target.resolve()
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload == {"Q1a": {"finite": 1.5, "missing": None, "infinite": None}}
    assert "NaN" not in target.read_text(encoding="utf-8")
