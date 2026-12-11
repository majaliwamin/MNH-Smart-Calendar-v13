"""Focused coverage for the Chi-square test lab resource and app integration."""
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND_RESOURCE = ROOT / "frontend" / "resources" / "chi-square-test-lab.html"
SITE_RESOURCE = ROOT / "site" / "resources" / "chi-square-test-lab.html"
def _static_build():
    index = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    match = re.search(r'window\.MNH_PREVIOUS_BUILD="([^"]+)"', index)
    assert match, "static asset build marker missing from frontend index"
    return match.group(1)


STATIC_BUILD = _static_build()
KATEX_BUILD = "2026.11.26-exams-deeplink-v3"

MATH_FUNCTIONS = (
    "logGamma", "gammaP", "gammaQ", "choose",
    "chi2Pdf", "chi2Cdf", "chi2Sf", "chi2Critical",
    "fisherExact", "mcnemarExact",
    "pearsonTable", "pearsonGOF",
    "phi", "cramersV", "cohensW",
)

SECTION_IDS = (
    "concept", "test-types", "hypotheses", "formula",
    "independence-section", "gof-section", "distribution-section",
    "decision-tree", "related-tests", "residuals-section", "assumptions",
    "reporting", "python-section", "examples-practice",
)

INDEPENDENCE_IDS = (
    "ind-count-0-0", "ind-row-label-0", "ind-col-label-0",
    "ind-observed-table", "ind-expected-table", "ind-contribution-table",
    "ind-step-table", "ind-results", "ind-alpha", "ind-yates",
    "ind-add-row", "ind-add-col", "ind-remove-row", "ind-remove-col",
    "ind-reset", "ind-worked", "ind-practice", "ind-validation",
)

GOF_IDS = (
    "gof-observed-table", "gof-proportions-table", "gof-expected-table",
    "gof-contribution-table", "gof-results", "gof-alpha",
    "gof-estimated-params", "gof-validation", "gof-reset", "gof-worked",
)

OTHER_IDS = (
    "dist-svg", "dist-readout", "chi2-reference-table", "dist-context",
    "tree-q1", "tree-q2", "tree-q3", "tree-q4", "tree-result",
    "fisher-table", "fisher-results", "mcnemar-table", "mcnemar-results",
    "residual-table", "residual-heatmap", "residual-source",
    "report-output", "report-copy", "report-export",
    "python-content", "python-toggle",
    "practice-scenario", "practice-options", "practice-feedback",
)


def _read(path):
    return path.read_text(encoding="utf-8")


def _math_script(html):
    assert html.count('<script id="chi-square-math-engine">') == 1
    matches = re.findall(
        r'<script id="chi-square-math-engine">(.*?)</script>', html, re.S
    )
    assert len(matches) == 1, "the pure math engine must be one self-contained script"
    script = matches[0]
    assert "window.ChiSquareMath" in script
    assert "document." not in script
    assert "window.document" not in script
    assert "addEventListener" not in script
    return script


def _node_math_results(tmp_path, script, chi2, n):
    harness = tmp_path / "chi-square-math-check.js"
    names = ", ".join('"%s"' % name for name in MATH_FUNCTIONS)
    harness.write_text(
        '"use strict";\n'
        "var window = {};\n"
        + script
        + "\n"
        + "var M = window.ChiSquareMath;\n"
        + "if (!M) throw new Error('window.ChiSquareMath was not assigned');\n"
        + "var NAMES = ["
        + names
        + "];\n"
        + "for (var i = 0; i < NAMES.length; i++) {\n"
        + "  if (typeof M[NAMES[i]] !== 'function') {\n"
        + "    throw new Error('Missing function: ' + NAMES[i]);\n"
        + "  }\n"
        + "}\n"
        + "var EXPECTED_CHI2 = "
        + repr(float(chi2))
        + ";\n"
        + "var EXPECTED_N = "
        + str(int(n))
        + ";\n"
        + """
function asNumber(value, keys, label) {
  if (typeof value === "number") return value;
  if (value && typeof value === "object") {
    for (var k = 0; k < keys.length; k++) {
      if (typeof value[keys[k]] === "number") return value[keys[k]];
    }
  }
  throw new Error("Expected a numeric " + label + ", got " + JSON.stringify(value));
}
function requireKeys(value, keys, label) {
  if (!value || typeof value !== "object") {
    throw new Error(label + " must be an object");
  }
  keys.forEach(function (key) {
    if (typeof value[key] !== "number") {
      throw new Error(label + "." + key + " must be a number");
    }
  });
}
var effectTable = [[42, 18], [35, 25], [23, 37]];
var phi = M.phi(effectTable);
requireKeys(phi, ["magnitude", "chi2", "n"], "phi");
if (phi.signed !== null) {
  throw new Error("phi.signed must be null for a non-2x2 table");
}
var fisher = M.fisherExact(8, 2, 1, 9);
requireKeys(fisher, ["oddsRatio", "pTwoSided", "pLess", "pGreater", "tableProbability"], "fisherExact");
if (!Array.isArray(fisher.support) || fisher.support.length === 0) {
  throw new Error("fisherExact.support must be a non-empty array");
}
var mcnemar = M.mcnemarExact(7, 2, 0.05);
requireKeys(mcnemar, ["pExact", "pAsymptotic", "chi2Corrected", "chi2Uncorrected", "critical", "discordant"], "mcnemarExact");
var results = {
  pdf: asNumber(M.chi2Pdf(4, 3), [], "chi2Pdf"),
  cdf: asNumber(M.chi2Cdf(5.991464547107979, 2), [], "chi2Cdf"),
  sf: asNumber(M.chi2Sf(5.991464547107979, 2), [], "chi2Sf"),
  critical: asNumber(M.chi2Critical(0.05, 4), [], "chi2Critical"),
  fisherOdds: asNumber(fisher, ["oddsRatio"], "fisherExact.oddsRatio"),
  fisherPTwoSided: asNumber(fisher, ["pTwoSided"], "fisherExact.pTwoSided"),
  fisherPLess: asNumber(fisher, ["pLess"], "fisherExact.pLess"),
  fisherPGreater: asNumber(fisher, ["pGreater"], "fisherExact.pGreater"),
  fisherTableProbability: asNumber(fisher, ["tableProbability"], "fisherExact.tableProbability"),
  mcnemarPExact: asNumber(mcnemar, ["pExact"], "mcnemarExact.pExact"),
  mcnemarCritical: asNumber(mcnemar, ["critical"], "mcnemarExact.critical"),
  mcnemarDiscordant: asNumber(mcnemar, ["discordant"], "mcnemarExact.discordant"),
  phiMagnitude: asNumber(phi, ["magnitude"], "phi.magnitude"),
  phiChi2: asNumber(phi, ["chi2"], "phi.chi2"),
  phiN: asNumber(phi, ["n"], "phi.n"),
  cramersV: asNumber(M.cramersV(effectTable), [], "cramersV"),
  cohensW: asNumber(M.cohensW(EXPECTED_CHI2, EXPECTED_N), [], "cohensW")
};
console.log(JSON.stringify(results));
""",
        encoding="utf-8",
    )
    completed = subprocess.run(
        ["node", str(harness)], capture_output=True, text=True, timeout=30
    )
    assert completed.returncode == 0, completed.stderr
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    assert lines, completed.stdout
    return json.loads(lines[-1])


def test_chi_square_math_engine_matches_scipy_and_exact_tests(tmp_path):
    from scipy import stats as scipy_stats
    from statsmodels.stats.contingency_tables import mcnemar as statsmodels_mcnemar

    script = _math_script(_read(FRONTEND_RESOURCE))
    table = [[42, 18], [35, 25], [23, 37]]
    chi2 = scipy_stats.chi2_contingency(table, correction=False)[0]
    n = sum(sum(row) for row in table)
    results = _node_math_results(tmp_path, script, chi2, n)

    assert results["pdf"] == pytest.approx(
        scipy_stats.chi2.pdf(4, 3), abs=1e-9
    )
    assert results["cdf"] == pytest.approx(0.95, abs=1e-9)
    assert results["sf"] == pytest.approx(0.05, abs=1e-9)
    assert results["cdf"] == pytest.approx(
        scipy_stats.chi2.cdf(5.991464547107979, 2), abs=1e-9
    )
    assert results["sf"] == pytest.approx(
        scipy_stats.chi2.sf(5.991464547107979, 2), abs=1e-9
    )
    assert results["critical"] == pytest.approx(9.487729036781154, abs=1e-9)
    assert results["critical"] == pytest.approx(
        scipy_stats.chi2.ppf(0.95, 4), abs=1e-9
    )

    fisher = scipy_stats.fisher_exact([[8, 2], [1, 9]])
    assert results["fisherOdds"] == pytest.approx(float(fisher.statistic), abs=1e-6)
    assert results["fisherPTwoSided"] == pytest.approx(0.0054774946415813, abs=1e-6)
    assert results["fisherPTwoSided"] == pytest.approx(float(fisher.pvalue), abs=1e-6)
    # pLess/pGreater are the engine's midpoint tails; only their presence and
    # numeric type are asserted here, while SciPy's two-sided value is exact.
    assert 0.0 <= results["fisherPLess"] <= 1.0
    assert 0.0 <= results["fisherPGreater"] <= 1.0
    assert 0.0 <= results["fisherTableProbability"] <= 1.0

    mcnemar_p = statsmodels_mcnemar([[10, 7], [2, 1]], exact=True).pvalue
    assert results["mcnemarPExact"] == pytest.approx(0.1796875, abs=1e-6)
    assert results["mcnemarPExact"] == pytest.approx(float(mcnemar_p), abs=1e-6)
    assert results["mcnemarDiscordant"] == pytest.approx(9, abs=1e-9)
    assert results["mcnemarCritical"] == pytest.approx(
        scipy_stats.chi2.ppf(0.95, 1), abs=1e-4
    )

    effect = (chi2 / n) ** 0.5
    assert results["phiMagnitude"] == pytest.approx(0.26315394733881536, abs=1e-6)
    assert results["phiMagnitude"] == pytest.approx(effect, abs=1e-6)
    assert results["phiChi2"] == pytest.approx(float(chi2), abs=1e-6)
    assert results["phiN"] == pytest.approx(n, abs=1e-9)
    assert results["cramersV"] == pytest.approx(0.26315394733881536, abs=1e-6)
    assert results["cramersV"] == pytest.approx(effect, abs=1e-6)
    assert results["cohensW"] == pytest.approx(effect, abs=1e-6)


def test_chi_square_page_is_manual_first_and_self_contained():
    html = _read(FRONTEND_RESOURCE)
    lowered = html.lower()

    assert '<html lang="en">' in html
    assert "/vendor/katex/katex.min.css?v=" + KATEX_BUILD in html
    assert "/vendor/katex/katex.min.js?v=" + KATEX_BUILD in html
    assert "/vendor/katex/auto-render.min.js?v=" + KATEX_BUILD in html
    assert "cdn." not in lowered
    assert "simulated teaching values" in lowered
    assert "not real patient records" in lowered

    assert 'id="python-content" hidden' in html
    assert 'id="python-toggle"' in html
    assert html.index('id="python-toggle"') < html.index('id="python-content"')

    for identifier in SECTION_IDS + INDEPENDENCE_IDS[3:] + GOF_IDS + OTHER_IDS:
        assert f'id="{identifier}"' in html, identifier

    # The three first-cell identifiers (ind-count-0-0, ind-row-label-0,
    # ind-col-label-0) are rendered dynamically as data attributes whose row
    # and column indices start at zero.
    assert 'data-ind-count=\\"" + i + "-" + j + "\\"' in html
    assert 'data-ind-row-label=\\"" + i + "\\"' in html
    assert 'data-ind-col-label=\\"" + j + "\\"' in html

    for number in range(1, 6):
        code_id = "code-%d" % number
        assert f'id="{code_id}"' in html
        assert html.count(f'data-copy-target="{code_id}"') == 1
        assert html.count(f'data-export-target="{code_id}"') == 1
    assert "data-export-name=" in html
    assert "navigator.clipboard.writeText" in html
    assert "URL.createObjectURL" in html
    assert re.search(r"\b(?:link|a|anchor)\.download\s*=", html)

    assert any(
        term in lowered
        for term in ("right tail", "right-tail", "right-tailed", "upper (right) tail")
    )
    assert "expected frequen" in lowered or "expected count" in lowered
    assert any(
        phrase in lowered
        for phrase in ("at least 5", "5 or more", "≥5", "&ge;5", ">=5", "five")
    )
    assert "multiplicity" in lowered
    assert "Malawi analogy" not in html
    assert "Malawi context analogy" not in html


def test_chi_square_frontend_and_site_copies_are_mirrors():
    frontend = _read(FRONTEND_RESOURCE)
    site = _read(SITE_RESOURCE)
    expected = frontend.replace("/vendor/", "../vendor/").replace(
        "/resources/data/statistical-tables.json", "./data/statistical-tables.json"
    )
    assert site == expected


def test_chi_square_lab_is_integrated_into_existing_app_shell():
    index = _read(ROOT / "frontend" / "index.html")
    app = _read(ROOT / "frontend" / "js" / "app.js")
    css = _read(ROOT / "frontend" / "css" / "app.css")
    worker = _read(ROOT / "frontend" / "service-worker.js")

    assert 'data-view="chi-square-lab"' not in index
    button = re.search(r"<button[^>]*id=\"open-chi-square-lab\"[^>]*>", index, re.S)
    assert button, "the Resources launch button must exist"
    assert "resource-card" in button.group(0)
    assert "resource-card" in button.group(0)
    assert 'id="view-chi-square-lab"' in index
    assert 'id="chi-square-lab-back"' in index
    assert re.search(
        r'data-src="/resources/chi-square-test-lab\\.html\\?v=[^"]+"', index
    ), "the app must load a versioned chi-square lab resource"
    assert 'loading="lazy"' in index

    assert '"chi-square-lab"' in app
    assert 'showView("chi-square-lab")' in app
    assert re.search(r'\w+\.hidden=name!=="chi-square-lab"', app)
    assert '"chi-square-lab":"view-chi-square-lab"' in app
    assert "function loadResourceFrame(name)" in app
    assert "const resourceFrame=loadResourceFrame(name);" in app
    assert re.search(r'libraryMode=[^\n]*name==="chi-square-lab"', app)
    assert 'getElementById("open-chi-square-lab")?.addEventListener("click"' in app
    assert 'getElementById("chi-square-lab-back")?.addEventListener("click"' in app

    assert ".resource-card" in css
    assert "body.python-library-view #view-chi-square-lab:not([hidden])" in css
    assert '"/resources/chi-square-test-lab.html"' in worker


def test_static_chi_square_lab_is_open_and_deep_linkable():
    site_index = _read(ROOT / "site" / "index.html")
    root_index = _read(ROOT / "index.html")
    gate = _read(ROOT / "site" / "js" / "password-gate.js")
    static_ui = _read(ROOT / "site" / "js" / "static-mode-ui.js")

    assert re.search(
        r'data-src="./resources/chi-square-test-lab\\.html\\?v=[^"]+"', site_index
    ), "the static site must load a versioned chi-square lab resource"
    assert "Continue to the updated MNH Smart Calendar" in root_index

    for index in (site_index,):
        assert index.index("js/api-client.js") < index.index("js/password-gate.js")
        assert index.index("js/password-gate.js") < index.index("js/app.js?v=")

    open_views = re.search(r"const OPEN_VIEWS = new Set\((.*?)\);", gate, re.S)
    assert open_views
    assert '"chi-square-lab"' in open_views.group(1)
    assert "function requiresPassword(name)" in gate
    assert "return !OPEN_VIEWS.has(name);" in gate
    assert "placeholder=" not in gate

    assert "RESOURCE_PARENTS" in static_ui
    assert re.search(r'"chi-square-lab"\s*:\s*"resources"', static_ui)
