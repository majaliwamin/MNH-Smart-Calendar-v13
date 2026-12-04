"""Structure and data-integrity tests for the visual hypothesis-testing lab."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUILD = "2026.12.04-crara-conversation-v2"


def test_generated_tables_use_validated_distribution_values():
    data = json.loads(
        (ROOT / "frontend" / "resources" / "data" / "statistical-tables.json").read_text(encoding="utf-8")
    )
    assert "scipy" in data["metadata"]["generated_by"]
    assert "CDF" in data["metadata"]["method"] and "PPF" in data["metadata"]["method"]
    assert data["z"]["critical_values"]["two_tailed"]["0.05"] == pytest.approx(1.959964, abs=1e-5)
    assert data["z"]["worked_lookup"]["cumulative"] == pytest.approx(0.9772, abs=1e-9)
    assert data["z"]["worked_lookup"]["two_tailed_p_full_precision"] == pytest.approx(0.0455, abs=1e-4)
    t_alpha_index = data["t"]["two_tailed_alpha"].index("0.05")
    assert data["t"]["two_tailed"]["24"][t_alpha_index] == pytest.approx(2.0639, abs=1e-4)
    assert data["chi2"]["values"]["2"][1] == pytest.approx(5.9915, abs=1e-4)
    assert data["f"]["values"]["2:60"][1] == pytest.approx(3.1504, abs=1e-4)


def test_alpha_controls_match_generated_table_keys():
    data = json.loads(
        (ROOT / "frontend" / "resources" / "data" / "statistical-tables.json").read_text(encoding="utf-8")
    )
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    alpha_options = set(re.findall(r'<option value="([0-9.]+)"[^>]*>[0-9.]+</option>', html))
    assert alpha_options == {"0.1", "0.05", "0.025", "0.01", "0.005"}
    assert alpha_options <= set(data["z"]["critical_values"]["one_tailed"])
    assert alpha_options <= set(data["z"]["critical_values"]["two_tailed"])
    assert alpha_options <= set(data["t"]["one_tailed_alpha"])
    assert alpha_options <= set(data["t"]["two_tailed_alpha"])
    assert alpha_options <= set(data["chi2"]["right_tail_alpha"])
    assert alpha_options <= set(data["f"]["right_tail_alpha"])


def test_table_builder_reproduces_committed_dataset():
    spec = importlib.util.spec_from_file_location(
        "build_statistical_tables", ROOT / "scripts" / "build_statistical_tables.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    generated = module.build()
    committed = json.loads(
        (ROOT / "frontend" / "resources" / "data" / "statistical-tables.json").read_text(encoding="utf-8")
    )
    generated["metadata"]["generated_by"] = committed["metadata"]["generated_by"]
    assert generated == committed


def test_lab_page_is_manual_first_and_self_contained():
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    assert "/vendor/katex/katex.min.css" in html
    assert "/vendor/katex/auto-render.min.js" in html
    assert "row **2.0**" not in html  # the page uses literal markup, not model prose
    assert "row <strong>2.0</strong>" in html
    assert "column <strong>0.00</strong>" in html
    assert "0.9772" in html and "0.0455" in html
    assert "id=\"python-content\" hidden" in html
    assert "id=\"unlock-python\"" in html
    assert "id=\"python-lock\"" in html
    assert html.index('id="python-lock"') < html.index('id="python-content"')
    for table in ("z", "t", "chi2", "f"):
        assert f'data-table="{table}"' in html
    for control in ("dist-alpha", "dist-tails", "dist-direction", "dist-z"):
        assert f'id="{control}"' in html
    assert "simulated teaching values" in html.lower()
    assert "not real patient records" in html.lower()
    assert "cdn." not in html.lower()
    assert 'id="decision-routes"' in html
    assert 'id="advanced"' in html and 'id="errors"' in html
    assert html.count('class="pair"') == 3
    assert "function labelBox" in html
    assert 'svg += labelBox(X(z) - 54, 8, "Observed z="' in html
    assert "X(rightCrit) + 5" not in html
    assert "Y(0.045)" not in html


def test_decision_routes_are_explicit_and_systematic():
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    assert 'id="decision-routes"' in html
    assert "02A · Two decision routes — critical region and p-value" in html
    assert "James Chirombo" in html and "STAT 8100" in html
    assert "Route A — Critical region approach" in html
    assert "Route B — p-value approach" in html
    assert "probability of observing sample data at least as extreme" in html
    assert "assuming \\(H_0\\) is true" in html
    assert "\\(p\\le\\alpha\\)" in html and "\\(p&gt;\\alpha\\)" in html
    assert "The p-value is <strong>not</strong> \\(P(H_0\\text{ is true})\\)" in html
    assert "do not reject \\(H_0\\)" in html
    assert "Step 9 — Decision by both routes" in html
    assert "Critical region route:" in html and "p-value route:" in html
    decision_section = html[html.index('id="decision-routes"'):html.index('id="advanced"')]
    assert html.index('id="decision-routes"') < html.index('id="advanced"')
    assert decision_section.count('class="route"') == 4


def test_must_program_means_example_uses_both_routes():
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    deployed = (ROOT / "site" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    assert 'id="must-program-means"' in html
    assert '<span>02A·1</span> MUST program means example' in html
    assert "Malawi University of Science and Technology (MUST)" in html
    for program in ("Medical Microbiology", "Immunology", "Sports Science",
                    "Computer Science", "Disaster and Risk Management"):
        assert program in html
    assert "\\(H_0: \\mu_{MM}=\\mu_{IM}=\\mu_{SS}=\\mu_{CS}=\\mu_{DRM}\\)" in html
    assert "not all program means are equal" in html
    assert "one-way ANOVA with \\(k=5\\) programs" in html
    assert "\\(N-k=N-5\\)" in html
    assert "\\(F_{\\text{obs}}&gt;F_{0.95;4,N-5}\\)" in html
    assert "\\(p=P(F_{4,N-5}\\ge F_{\\text{obs}}\\mid H_0\\text{ is true})\\)" in html
    assert "[sufficient / insufficient] evidence that mean Physics scores differ" in html
    assert 'id="must-program-means"' in deployed
    assert "Malawi University of Science and Technology (MUST)" in deployed


def test_advanced_pairs_use_both_tables_with_precise_float_examples():
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    assert "\\(\\Phi(3.27)=0.999462\\)" in html
    assert "\\(\\phi(3.27)=0.001901\\)" in html
    assert "\\(\\Phi(5.63)=0.999999991\\)" in html
    assert "\\(\\phi(5.63)=5.22\\times10^{-8}\\)" in html
    assert "\\(\\Phi(-2.18)=1-\\Phi(2.18)\\)" in html
    assert "row <strong>3.2</strong> and column <strong>0.07</strong>" in html
    assert "3.0905" in html and "0.00324" in html
    assert "2.9146" in html and "5.05\\times10^{-7}" in html
    assert "2.1314" in html and "2.4899" in html and "0.04560" in html
    for phrase in ("Z-table", "t-table", "<strong>Analogy:</strong>", "row <strong>df = 24</strong>",
                   "row <strong>df = 60</strong>", "row <strong>df = 15</strong>"):
        assert phrase in html
    assert "Malawi analogy" not in html


def test_error_examples_explain_harms_and_contextual_severity():
    html = (ROOT / "frontend" / "resources" / "hypothesis-testing-lab.html").read_text(encoding="utf-8")
    assert "Barabbas" in html and "innocent person" in html
    assert "<strong>Type I</strong> · false positive" in html
    assert "<strong>Type II</strong> · false negative" in html
    assert "Delayed treatment, complications, onward transmission and avoidable death" in html
    assert "Punishment of the innocent, lost liberty, damage to public trust" in html
    assert "beyond reasonable doubt" in html
    assert "Seriousness is a contextual judgement" in html


def test_lab_is_integrated_into_existing_app_shell():
    index = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "css" / "app.css").read_text(encoding="utf-8")
    worker = (ROOT / "frontend" / "service-worker.js").read_text(encoding="utf-8")

    assert 'data-view="hypothesis-lab"' not in index
    assert 'id="open-hypothesis-lab"' in index
    assert 'id="view-hypothesis-lab"' in index
    assert 'id="hypothesis-lab-back"' in index
    assert 'data-src="/resources/hypothesis-testing-lab.html?v=2026.12.04-crara-conversation-v2"' in index
    assert 'loading="lazy"' in index

    assert '"hypothesis-lab"' in app
    assert "function loadResourceFrame(name)" in app
    assert "const resourceFrame=loadResourceFrame(name);" in app
    assert 'showView("hypothesis-lab")' in app
    assert 'hypothesis.hidden=name!=="hypothesis-lab"' in app
    assert 'getElementById("open-hypothesis-lab")?.addEventListener("click"' in app
    assert 'getElementById("hypothesis-lab-back")?.addEventListener("click"' in app
    assert 'body.python-library-view #view-hypothesis-lab:not([hidden])' in css

    assert '"/resources/hypothesis-testing-lab.html"' in worker
    assert '"/resources/data/statistical-tables.json"' in worker


def test_build_string_is_unchanged():
    assert '"2026.12.04-crara-conversation-v2"' in (
        ROOT / "backend" / "app" / "config.py"
    ).read_text(encoding="utf-8")
    assert f'window.MNH_BUILD="{BUILD}"' in (
        ROOT / "frontend" / "index.html"
    ).read_text(encoding="utf-8")
    assert f'const BUILD = "{BUILD}"' in (
        ROOT / "frontend" / "service-worker.js"
    ).read_text(encoding="utf-8")
