import base64
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "frontend/resources"
SITE = ROOT / "site/resources"
NOTEBOOK = FRONT / "stat8100_biostatistics_epidemiology_practical.ipynb"
OUTPUTS = FRONT / "stat8100_anc_manual_outputs.json"
QUESTIONS = [f"Q{i}" for i in range(1, 11)]


def test_output_bundle_is_derived_from_the_current_executed_notebook():
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    outputs = json.loads(OUTPUTS.read_text(encoding="utf-8"))
    assert outputs["source"] == "executed_jupyter_notebook"
    assert outputs["source_notebook_blob_sha"] == hashlib.sha1(b"blob " + str(NOTEBOOK.stat().st_size).encode("ascii") + b"\0" + NOTEBOOK.read_bytes()).hexdigest()
    assert set(outputs["questions"]) == set(QUESTIONS)
    for question in QUESTIONS:
        items = outputs["questions"][question]
        assert items
        assert all(item["kind"] in {"text", "image"} for item in items)
        assert all("html" not in item for item in items)
        for item in items:
            if item["kind"] == "image":
                assert item["data"].startswith("data:image/png;base64,")
                base64.b64decode(item["data"].split(",", 1)[1], validate=True)
            else:
                assert isinstance(item.get("text"), str) and item["text"]
                assert not item["text"].startswith("MNH_VERIFIED_RESULTS_JSON:")


def test_frontend_and_github_pages_output_bundles_match():
    assert OUTPUTS.read_bytes() == (SITE / OUTPUTS.name).read_bytes()


def test_manual_solution_pages_load_the_output_drawer_assets():
    for path in (
        FRONT / "stat8100_anc_manual_worked_solutions.html",
        SITE / "stat8100_anc_manual_worked_solutions.html",
    ):
        page = path.read_text(encoding="utf-8")
        assert 'stat8100_anc_manual_outputs.css' in page
        assert 'stat8100_anc_manual_outputs.js' in page
        assert 'code-edit-config.js' in page
        for number in range(1, 11):
            assert re.search(rf'<section id="Q{number}">', page)


def test_output_drawer_uses_safe_text_rendering_and_half_screen_layout():
    script = (FRONT / "stat8100_anc_manual_outputs.js").read_text(encoding="utf-8")
    style = (FRONT / "stat8100_anc_manual_outputs.css").read_text(encoding="utf-8")
    assert 'textContent' in script and 'appendRenderedTable' in script
    assert 'JSON.stringify(results' not in script
    assert 'appendQuestionSpecificVisual' in script
    assert 'contentEditable = "false"' in script
    assert 'MNH_VERIFIED_RESULTS_JSON:' in script
    assert 'anc-output-table' in style
    assert 'anc-output-chart' in style
    assert 'anc-output-paragraph' in style
    outputs = json.loads(OUTPUTS.read_text(encoding="utf-8"))["questions"]
    assert any(item["kind"] == "image" for question in QUESTIONS[1:] for item in outputs[question])
    assert any("preterm" in item.get("text", "").lower() and "low birthweight" in item.get("text", "").lower() for item in outputs["Q1"])
    assert 'insertAdjacentHTML' not in script
    assert 'innerHTML' not in script
    assert 'resource-code/authorize' in script
    assert 'resource-output/' in script
    assert 'width:min(50vw,760px)' in style

def test_output_editor_uses_render_api_fallback_on_both_deployments():
    front_script = (FRONT / "stat8100_anc_manual_outputs.js").read_text(encoding="utf-8")
    site_script = (SITE / "stat8100_anc_manual_outputs.js").read_text(encoding="utf-8")
    fallback = 'window.location.hostname === "majaliwamin.github.io" ? "https://mnh-smart-calendar-v13.onrender.com" : ""'
    assert fallback in front_script
    assert fallback in site_script
    assert 'window.MNH_API_BASE_URL || DEFAULT_API_BASE' in front_script
    assert front_script == site_script
