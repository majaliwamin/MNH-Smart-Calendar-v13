"""Unit tests for conservative MNH notebook error suggestions."""
from pathlib import Path
import importlib.util
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "runtime" / "mnh_assistant.py"
SPEC = importlib.util.spec_from_file_location("mnh_assistant", MODULE_PATH)
assistant = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = assistant
SPEC.loader.exec_module(assistant)


def test_missing_package_suggestion_uses_kernel_magic():
    result = assistant.diagnose_exception(ModuleNotFoundError("No module named 'lifelines'"))
    assert result is not None
    assert result.replacement == "%pip install lifelines"
    assert result.confidence == "High"


def test_common_alias_name_errors_are_explained():
    for alias, expected in [("pd", "import pandas as pd"), ("np", "import numpy as np"),
                            ("plt", "import matplotlib.pyplot as plt")]:
        result = assistant.diagnose_exception(NameError(f"name '{alias}' is not defined"))
        assert result is not None
        assert result.replacement == expected


def test_key_error_suggests_inspecting_exact_columns_not_guessing():
    result = assistant.diagnose_exception(KeyError("birth_weight"))
    assert result is not None
    assert "df.columns.tolist()" in result.replacement
    assert "birth_weight" in result.explanation


def test_unknown_errors_do_not_receive_a_guessed_fix():
    assert assistant.diagnose_exception(RuntimeError("unknown failure")) is None


def test_installer_copies_assistant_and_creates_private_ipython_startup():
    installer = (MODULE_PATH.parent / "setup-windows.ps1").read_text(encoding="utf-8")
    assert 'mnh_assistant.py' in installer
    assert 'profile_default\\startup' in installer
    assert '10-mnh-assistant.py' in installer
