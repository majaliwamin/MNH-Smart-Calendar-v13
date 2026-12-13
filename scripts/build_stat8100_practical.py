"""Build the STAT 8100 notebook and the searchable HTML companion."""

from __future__ import annotations

import html
import json
import re
import sys
import tempfile
from pathlib import Path

from stat8100_code_cells import CODE, QUESTION_CODE, QUESTION_TITLES
from stat8100_guides import GUIDES
from stat8100_special_guides import Q2B_IQR_CALCULATION_GUIDE_HTML, Q5A_SPECIAL_GUIDE_HTML, Q10E_SPECIAL_GUIDE_HTML, Q7_CHI_SQUARE_SPECIAL_GUIDE_HTML
from stat8100_reporting import work_report, worked_template_examples

ROOT = Path(__file__).resolve().parents[1]
RESOURCE_DIR = ROOT / "frontend" / "resources"
NOTEBOOK_PATH = RESOURCE_DIR / "stat8100_biostatistics_epidemiology_practical.ipynb"
HTML_PATH = RESOURCE_DIR / "stat8100_practical_companion.html"
RESULTS_PATH = RESOURCE_DIR / "stat8100_practical_results.json"
OUTPUTS_PATH = RESOURCE_DIR / "stat8100_anc_manual_outputs.json"

def _atomic_write_text(path: Path, text: str) -> None:
    """Write a generated text artifact without exposing a partially written file."""
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", delete=False,
    ) as handle:
        handle.write(text)
        temporary = Path(handle.name)
    temporary.replace(path)


BUILD_LABEL = "STAT 8100 · Lectures 1–6 · simulated teaching datasets"
EXTENSION_GUARD_QUERY = "2026.11.30-multi-csv-loader-v1"
CODE_EDIT_QUERY = "2026.12.07-code-theme-icons-v2"
def _typeset_statistical_notation(value: str) -> str:
    """Use conventional mathematical notation in guide prose and generated Markdown/HTML."""
    value = str(value)
    replacements = [
        ("P(preterm)", r"\(P(\text{preterm})\)"),
        ("P(low birth weight)", r"\(P(\text{low birth weight})\)"),
        ("mu_Yes = mu_No", r"\(\mu_{\mathrm{Yes}}=\mu_{\mathrm{No}}\)"),
        ("mu_Yes != mu_No", r"\(\mu_{\mathrm{Yes}}\ne\mu_{\mathrm{No}}\)"),
        ("mu_Yes", r"\(\mu_{\mathrm{Yes}}\)"),
        ("mu_No", r"\(\mu_{\mathrm{No}}\)"),
        ("SE = SD/sqrt(n)", r"\(SE=s/\sqrt{n}\)"),
        ("SD/sqrt(n)", r"\(s/\sqrt{n}\)"),
        ("1/sqrt(n)", r"\(1/\sqrt{n}\)"),
        ("R-squared", r"\(R^2\)"),
    ]
    for old, new in replacements:
        value = value.replace(old, new)
    value = re.sub(r"\bR-squared\s*=\s*([0-9.]+)", lambda match: r"\(R^2=" + match.group(1) + r"\)", value)
    value = re.sub(r"\bH0\b", lambda _: r"\(H_0\)", value)
    value = re.sub(r"\bH1\b", lambda _: r"\(H_1\)", value)
    value = re.sub(r"\balpha\s*=\s*([0-9.]+)",
                   lambda match: r"\(\alpha=" + match.group(1) + r"\)", value)
    value = re.sub(r"\bp\s*!=\s*([0-9.]+)",
                   lambda match: r"\(p\ne" + match.group(1) + r"\)", value)
    value = re.sub(r"\bp\s*=\s*([0-9.]+)",
                   lambda match: r"\(p=" + match.group(1) + r"\)", value)
    value = re.sub(r"\bp\s*<=\s*alpha\b", lambda _: r"\(p\le\alpha\)", value)
    value = re.sub(r"\bp\s*<\s*0\.05\b", lambda _: r"\(p<0.05\)", value)
    value = re.sub(r"\bx/n\b", lambda _: r"\(x/n\)", value)
    return value


DATA_HASHES = {
    "anc_cohort.csv": "EE9D58D5E484D62244B62E17910AEDE241B074B4E7F70D22C783F50DD6E9E1DA",
    "bp_paired.csv": "677B7643994C0C57CE9FA2C052EEB22086D5B20537E5D8FE1290A98B3AFEF786",
    "postpartum_survival.csv": "0099FFCFCC226141DD762E6ABD338343325DC360A8011FFC571CAB06AC332EF2",
}

AUDIT_FACTS = [
    ("All three CSVs load successfully.",
     "anc_cohort.csv is 400×14, bp_paired.csv is 60×3 and postpartum_survival.csv is 500×6."),
    ("Required columns are present.",
     "No expected analysis variable is absent. bp_paired.csv also contains an id column, which is useful for confirming the pairing."),
    ("Missingness is variable-specific.",
     "ANC: bmi 10, hb 18, anaemia 18; all other ANC variables have zero missing values. BP and survival datasets have no missing values."),
    ("Education uses a literal category name.",
     "The 55 'None' values are a real education level, not missing data. The loader uses keep_default_na=False so pandas does not silently convert them to NaN."),
    ("Binary coding is consistent.",
     "iptp3 uses Yes/No; preterm, low_bw and readmitted use 1/0 with the meanings stated in the practical."),
    ("Anaemia and low birth weight are internally consistent.",
     "(hb < 11) matches anaemia for all 382 evaluable records; (birthweight < 2500) matches low_bw for all 400 records."),
    ("Preterm has a documented definition discrepancy.",
     "Nine records have gest_age between 36.1 and 36.8 weeks but preterm = 0. The supplied preterm flag is used as the primary outcome; interpret it as the recorded clinical flag, not an exact recoding of decimal gest_age."),
    ("No duplicate identifiers or duplicate rows were found.",
     "ANC ids W001–W400, BP ids B01–B60 and survival ids P001–P500 are unique."),
    ("Outliers are plausible and retained.",
     "Gestational age has a left tail, birthweight has a few low/high IQR outliers and BP has a few extreme measurements. They are inspected, not deleted."),
    ("These are simulated teaching data.",
     "They are not real patient records and must not be used for clinical or public-health decisions."),
]

QUESTION_ORDER = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10"]
SUBQUESTION_ORDER = list(GUIDES.keys())

# Cells that reuse objects created by an earlier question cell must retain
# these prerequisites when copied as a standalone question cell.
CELL_PREREQUISITES = {
    "q8c": ["q8b"],
    "q8d": ["q8b"],
    "q8e": ["q8b", "q8d"],
    "q10f": ["q10e"],
}


def _md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(out)


def navigation_rows(question_id):
    rows = []
    for qid in SUBQUESTION_ORDER:
        if qid.split("(")[0] != question_id and not (
            question_id == "Q1" and qid.startswith("Q1")
        ):
            pass
        # Match Q1a/Q1b to Q1, Q10a to Q10, etc.
        prefix = qid[:len(question_id)]
        if prefix != question_id or (len(qid) > len(question_id) and qid[len(question_id)].isdigit()):
            continue
        guide = GUIDES[qid]
        code_cell = QUESTION_CODE[qid]
        code_text = "See code cell " + ", ".join(code_cell) if code_cell else "Not required — conceptual/interpretation task."
        rows.append([
            qid,
            _typeset_statistical_notation(guide["requirement"]),
            guide["classification"],
            _typeset_statistical_notation(guide["jupyter_action"]),
            code_text,
            _typeset_statistical_notation(guide["output_to_inspect"]),
            _typeset_statistical_notation(guide["interpretation"]),
            _typeset_statistical_notation(guide["reporting"]),
        ])
    return rows


def question_slug(question_id):
    return question_id.lower()


def classification_rows(results):
    """Build Q2(a)'s five-row concept table from the executed dataset audit."""
    audit = results.get("Audit", {})
    facility = audit.get("facility_levels", {})
    education = audit.get("education_levels", {})
    anc_rows = next(
        (row.get("rows") for row in audit.get("datasets", [])
         if row.get("dataset") == "anc_cohort.csv"),
        0,
    )
    return [
        ["facility_type", "Nominal", "Three unordered categories.",
         ", ".join(f"{k} (n={v})" for k, v in facility.items()) or "Levels not verified"],
        ["education", "Ordinal", "Ordered attainment, but gaps are not numeric distances.",
         ", ".join(f"{k} (n={v})" for k, v in education.items()) or "Levels not verified"],
        ["anc_visits", "Ratio", "Count with equal one-visit steps and a meaningful zero (no visits).",
         f"Non-negative whole-number count in the {anc_rows}-row ANC file."],
        ["bmi", "Ratio", "Measured kg/m² quantity with a meaningful zero and interpretable ratios.",
         "10 missing values; summarise on 390 evaluable records."],
        ["birthweight", "Ratio", "Measured mass with a meaningful zero and interpretable ratios.",
         f"Complete for all {anc_rows} records."],
    ]


def parent_question(subquestion_id):
    """Return Q10 for Q10a-f, otherwise the two-character parent question."""
    return "Q10" if subquestion_id.startswith("Q10") else subquestion_id[:2]


def guide_markdown(qid, results):
    guide = GUIDES[qid]
    report = work_report(qid, results)
    lines = [f"#### {qid} — {guide['title']}", ""]
    lines.append(f"**Practical requirement.** {_typeset_statistical_notation(guide['requirement'])}")
    lines.append(f"**Task classification.** {guide['classification']}")
    lines.append(f"**Code required.** {'Yes' if guide['code_required'] else 'No'}")
    lines.append("")
    lines.append("**Learning guide**")
    lines.append("")
    for point in guide["learning"]:
        lines.append(f"- {_typeset_statistical_notation(point)}")
    lines.append("")
    lines.append(f"**Output to inspect.** {_typeset_statistical_notation(guide['output_to_inspect'])}")
    lines.append("")
    lines.append(f"**Interpretation guidance.** {_typeset_statistical_notation(guide['interpretation'])}")
    lines.append("")
    lines.append(f"**Reporting guidance.** {_typeset_statistical_notation(guide['reporting'])}")
    lines.append("")
    lines.append(f"**Worked report from the executed notebook.** {_typeset_statistical_notation(report['text'])}")
    lines.append("")
    lines.append(f"*Verified source:* {report['source']}. *Teaching note:* {report['teach']}")
    lines.append("")
    if qid == "Q2b":
        q2b_rows = results.get("Q2b", [])
        units = {
            "age": "years", "bmi": "kg/m²", "hb": "g/dL",
            "gest_age": "weeks", "birthweight": "g",
        }
        lines.extend([
            "### Worked calculation: interquartile range (IQR)",
            "",
            "The IQR measures the spread of the middle 50% of the observations. First identify the 25th percentile (Q1) and 75th percentile (Q3), then subtract: **IQR = Q3 − Q1**.",
            "",
            "1. Work with one variable at a time and exclude only that variable's missing values.",
            "2. Order the remaining observations from smallest to largest.",
            "3. Find Q1 (25th percentile) and Q3 (75th percentile). The software's quantile convention may interpolate between adjacent observations.",
            "4. Subtract Q1 from Q3. Keep the unit of the original variable.",
            "",
            "**Illustrative calculation only (not the ANC quartile endpoints):** if Q1 = 22 years and Q3 = 30 years, IQR = 30 − 22 = **8 years**. This says the middle half of the illustrative ages spans 8 years; it is not the full minimum-to-maximum range.",
            "",
            "**Verified ANC dataset IQRs**",
            "",
            _md_table(
                ["Variable", "Non-missing n", "IQR", "Unit"],
                [[row["variable"], row["n_non_missing"], f'{row["IQR"]:g}', units.get(row["variable"], "")]
                 for row in q2b_rows],
            ),
            "",
            "For potential outlier screening, the lower fence is Q1 − 1.5 × IQR and the upper fence is Q3 + 1.5 × IQR. Values outside these fences should be inspected, not automatically deleted.",
            "",
        ])
    if qid == "Q2a":
        lines.extend([
            "**Measurement-scale classification table (verified against the supplied file)**",
            "",
            "Use only the four options given in the question: nominal, ordinal, interval, ratio.",
            "",
            _md_table(
                ["Variable", "Scale", "Why", "Verified evidence"],
                classification_rows(results),
            ),
            "",
        ])
    if qid == "Q5a":
        lines.extend(["", Q5A_SPECIAL_GUIDE_HTML, ""])
    elif qid == "Q10e":
        lines.extend(["", Q10E_SPECIAL_GUIDE_HTML, ""])
    lines.append(f"**Common mistakes.** {_typeset_statistical_notation(guide['common_mistakes'])}")
    lines.append("")
    return "\n".join(lines)


def build_notebook():
    """Build the notebook, using the last verified results for worked examples."""
    import nbformat as nbf

    results = {}
    if RESULTS_PATH.is_file():
        results = _strict_load(RESULTS_PATH)
    cells = []

    cells.append(nbf.v4.new_markdown_cell("\n".join([
        "# STAT 8100 — Biostatistics and Epidemiology Practical Companion",
        "",
        f"**{BUILD_LABEL}**",
        "",
        "This notebook is a complete, executable navigation guide for Questions 1–10. "
        "Run the reusable setup first, then select one or more CSV datasets according "
        "to the question you want to analyse. Every code cell has been executed against "
        "the bundled teaching datasets for verification; its output is preserved below the cell.",
        "",
        "## How to use this notebook",
        "",
        "- Run **Reusable setup** once. That single cell initialises the shared registry and displays the browser uploader; select one or more CSV or Excel datasets there. Once registered, run Q1–Q10 in any order without re-uploading.",
        "- Run **Dataset audit** once to reproduce the verification recorded below.",
        "- Every code cell and every output block has green **Copy** and blue **Export** buttons inside JupyterLab. Plots export as PNG, tables as CSV, printed text as TXT, and code cells as PY; no output or question code is left without actions.",
        "- For each question, read the learning guide, run the listed code cell(s), inspect the output, then write your own interpretation and report.",
        "- The `mark_done` cell at the end of each question updates the progress indicator.",
        "- Each reporting template is shown twice: once as a reusable sentence frame and once as a worked example filled from the executed notebook.",
        "",
        "## Navigation",
        "",
        _md_table(["Question", "Topic"], [[q, QUESTION_TITLES[q]] for q in QUESTION_ORDER]),
        "",
        "A searchable HTML version with expandable cards and copy-code buttons is available as "
        "`stat8100_practical_companion.html` in the same folder.",
        "",
    ])))

    cells.append(nbf.v4.new_markdown_cell("\n".join([
        "## Dataset audit — completed before implementation",
        "",
        _md_table(["Verification", "Finding"], AUDIT_FACTS),
        "",
        "### Source fingerprints (SHA-256, LF-normalised files)",
        "",
        _md_table(["File", "SHA-256"], [[name, digest] for name, digest in DATA_HASHES.items()]),
        "",
        "The supplied Google Drive files and the bundled `frontend/resources/samples` copies "
        "have identical LF-normalised content; the deployed sample files now use the Drive bytes.",
        "",
    ])))

    cells.append(nbf.v4.new_markdown_cell("## Reusable setup"))
    cells.append(nbf.v4.new_code_cell(CODE["setup"]))
    cells.append(nbf.v4.new_markdown_cell("## Dataset audit code"))
    cells.append(nbf.v4.new_code_cell(CODE["audit"]))

    for qid in QUESTION_ORDER:
        cells.append(nbf.v4.new_markdown_cell(
            f'<a id="{question_slug(qid)}"></a>\n\n## {qid}. {QUESTION_TITLES[qid]}'
        ))
        nav = navigation_rows(qid)
        cells.append(nbf.v4.new_markdown_cell("\n".join([
            "### Navigation table",
            "",
            _md_table(
                ["Question/Subquestion", "Practical requirement", "Task classification",
                 "Jupyter action", "Code", "Output to inspect",
                 "Interpretation guidance", "Reporting guidance"],
                nav,
            ),
            "",
        ])))
        for subid in SUBQUESTION_ORDER:
            prefix = subid[:len(qid)]
            if prefix != qid or (len(subid) > len(qid) and subid[len(qid)].isdigit()):
                continue
            cells.append(nbf.v4.new_markdown_cell(guide_markdown(subid, results)))
            for key in QUESTION_CODE[subid]:
                cells.append(nbf.v4.new_markdown_cell(f"**Code cell `{key}`**"))
                cells.append(nbf.v4.new_code_cell(CODE[key]))
            cells.append(nbf.v4.new_markdown_cell(
                f"**After running:** compare the actual output with the *Output to inspect* "
                f"and *Interpretation guidance* above, then complete the *Reporting guidance* "
                f"in your own words."
            ))
        cells.append(nbf.v4.new_code_cell(f'mark_done("{qid}")'))

    cells.append(nbf.v4.new_markdown_cell("\n".join([
        '<a id="reporting-templates"></a>',
        "## Reporting templates",
        "",
        "Each template keeps placeholders as a reusable writing pattern. The worked example immediately "
        "underneath fills every placeholder from the verified notebook output, so you can compare the "
        "frame with a completed, data-grounded sentence. Do not copy a result that does not match your own output.",
        "",
    ])))
    for example in worked_template_examples(results):
        cells.append(nbf.v4.new_markdown_cell("\n".join([
            f"### {example['title']}",
            "",
            "**Reusable pattern**",
            "",
            f"> {_typeset_statistical_notation(example['pattern'])}",
            "",
            f"**Worked example from {example['qid']}**",
            "",
            f"> {_typeset_statistical_notation(example['text'])}",
            "",
            f"*Verified source:* {example['source']}. *Teaching note:* {example['teach']}",
            "",
            f"See the executed {example['qid']} section above for the full output.",
            "",
        ])))

    cells.append(nbf.v4.new_markdown_cell("\n".join([
        '<a id="limitations"></a>',
        "## Limitations",
        "",
        "- The datasets are fixed-seed simulated teaching data, not real patient records.",
        "- The supplied `preterm` flag disagrees with a literal decimal `gest_age < 37` rule for nine records; the recorded flag is used as primary.",
        "- `lifelines` is not installed, so survival analysis uses statsmodels and a transparent log-rank implementation. The proportional-hazards check is an approximate Python Schoenfeld-residual screen, not a definitive proportional-hazards test.",
        "- Statistical associations from these observational data are not causal effects.",
        "- No biomedical threshold, guideline or population claim is inferred from these simulated data.",
        "",
    ])))

    cells.append(nbf.v4.new_markdown_cell("## Machine-readable verification record"))
    cells.append(nbf.v4.new_code_cell(CODE["results"]))

    notebook = nbf.v4.new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3"},
            "title": "STAT 8100 Biostatistics and Epidemiology Practical Companion",
        },
    )
    nbf.write(notebook, NOTEBOOK_PATH)
    return NOTEBOOK_PATH


def _code_block(key, requires_setup=True, code_id=None, source=None):
    # Preserve the executable source byte-for-byte, including its final newline.
    # The browser highlighter uses textContent, so copy buttons return this
    # exact string rather than a separately maintained UI representation.
    code = html.escape(CODE[key] if source is None else source)
    id_attr = ' id="' + html.escape(code_id) + '"' if code_id else ""
    requires_setup = requires_setup and key != "setup"
    attrs = f' data-cell="{html.escape(key)}"'
    prerequisites = CELL_PREREQUISITES.get(key, [])
    if requires_setup:
        attrs += ' data-requires-setup="true"'
        if prerequisites:
            attrs += ' data-prereqs="' + html.escape(" ".join(prerequisites)) + '"'
    label = "Code cell <code>" + html.escape(key) + "</code>"
    if requires_setup:
        label += " <span class=\"code-prereq\">· requires Reusable setup</span>"
        if prerequisites:
            label += (" <span class=\"code-prereq\">· also needs "
                      + html.escape(", ".join(prerequisites)) + "</span>")
        buttons = (
            '<span class="code-actions">'
            '<button class="copy-code" type="button" data-copy-mode="cell">Copy cell</button>'
            '</span>'
        )
    else:
        buttons = (
            '<span class="code-actions">'
            '<button class="copy-code" type="button" data-copy-mode="cell">Copy code</button>'
            '</span>'
        )
    return (
        '<div class="code-wrap"' + attrs + '>'
        '<div class="code-head"><span>' + label + '</span>' + buttons + '</div>'
        '<pre><code' + id_attr + ' class="language-python">' + code + '</code></pre></div>'
    )


def _visual_value(value):
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        if value and abs(value) < 0.001:
            return f"{value:.3g}"
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (int, str)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return " – ".join(_visual_value(item) for item in value)
    if isinstance(value, dict):
        return "; ".join(
            f"{key}: {_visual_value(item)}"
            for key, item in list(value.items())[:8]
        )
    return str(value)


def _visual_table(headers, rows):
    head = "".join("<th>" + html.escape(str(key)) + "</th>" for key in headers)
    body_rows = []
    for row in rows:
        cells = "".join(
            "<td>" + html.escape(_visual_value(row.get(key))) + "</td>"
            for key in headers
        )
        body_rows.append("<tr>" + cells + "</tr>")
    return (
        '<div class="verified-output-table-wrap"><table class="verified-output-table">'
        "<thead><tr>" + head + "</tr></thead><tbody>"
        + "".join(body_rows) + "</tbody></table></div>"
    )


def _visual_metrics(items):
    cards = []
    for label, value in items:
        cards.append(
            '<div class="verified-output-metric"><span>'
            + html.escape(str(label)) + "</span><strong>"
            + html.escape(_visual_value(value)) + "</strong></div>"
        )
    return '<div class="verified-output-metrics">' + "".join(cards) + "</div>"


def _visual_result_html(value, label=""):
    if isinstance(value, list):
        if value and all(isinstance(item, dict) for item in value):
            headers = list(dict.fromkeys(
                key for item in value for key in item.keys()
                if not isinstance(item.get(key), (dict, list, tuple))
            ))
            if headers:
                return _visual_table(headers, value)
            return "".join(_visual_result_html(item) for item in value)
        if value:
            return _visual_metrics([(label or "Result", value)])
        return ""

    if isinstance(value, dict):
        if value and all(isinstance(item, dict) for item in value.values()):
            columns = list(dict.fromkeys(
                key for item in value.values() for key in item.keys()
            ))
            rows = []
            for row_label, cells in value.items():
                row = {"Group": row_label}
                row.update(cells)
                rows.append(row)
            return _visual_table(["Group"] + columns, rows)

        scalar_items = [
            (key.replace("_", " ").strip().title(), item)
            for key, item in value.items()
            if not isinstance(item, (dict, list, tuple))
        ]
        nested_items = [
            (key.replace("_", " ").strip().title(), item)
            for key, item in value.items()
            if isinstance(item, (dict, list, tuple))
        ]
        parts = []
        if scalar_items:
            parts.append(_visual_metrics(scalar_items))
        for heading, item in nested_items:
            parts.append(
                '<section class="verified-output-subsection"><h5>'
                + html.escape(heading) + "</h5>"
                + _visual_result_html(item, heading) + "</section>"
            )
        return "".join(parts)

    return _visual_metrics([(label or "Result", value)])


FIGURE_OUTPUTS = {
    "Q2c": ("Q2", 0), "Q2d": ("Q2", 1), "Q3d": ("Q3", 0),
    "Q4": ("Q4", 0), "Q5": ("Q5", 0), "Q6": ("Q6", 0),
    "Q7a": ("Q7", 0), "Q8a": ("Q8", 0), "Q8c": ("Q8", 1),
    "Q9": ("Q9", 0), "Q10b": ("Q10", 0), "Q10c": ("Q10", 1),
    "Q10d": ("Q10", 2), "Q10f": ("Q10", 3),
}


def _verified_output(qid, results):
    value = results.get(qid)
    if value is None:
        return ""
    output_id = "verified-output-" + html.escape(qid, quote=True)
    visual = _visual_result_html(value)
    figure = ""
    figure_ref = FIGURE_OUTPUTS.get(qid)
    if figure_ref and OUTPUTS_PATH.is_file():
        try:
            bundle = _strict_load(OUTPUTS_PATH)
            question, index = figure_ref
            images = [
                item for item in bundle.get("questions", {}).get(question, [])
                if item.get("kind") == "image"
            ]
            if index < len(images):
                item = images[index]
                data = str(item.get("data") or "")
                if data.startswith("data:image/png;base64,"):
                    caption = html.escape(str(item.get("title") or "Executed notebook figure"))
                    figure = (
                        '<figure class="verified-output-figure"><img decoding="async" src="'
                        + html.escape(data, quote=True) + '" alt="' + caption
                        + '"><figcaption>' + caption + "</figcaption></figure>"
                    )
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            figure = ""
    return (
        '<div class="verified-output-wrap">'
        '<button class="notebook-output-toggle" type="button" '
        'aria-expanded="false" aria-controls="' + output_id + '">'
        '▶ View results &amp; figures</button>'
        '<div id="' + output_id + '" class="verified-output" hidden>'
        + visual + figure + "</div></div>"
    )

def _guide_html(qid, results):
    guide = GUIDES[qid]
    report = work_report(qid, results)
    learned = "".join(f"<li>{html.escape(_typeset_statistical_notation(point))}</li>" for point in guide["learning"])
    special_guide_html = ""
    calculation_guide_html = Q2B_IQR_CALCULATION_GUIDE_HTML if qid == "Q2b" else ""
    special_guides = {
        "Q5a": {
            "content": Q5A_SPECIAL_GUIDE_HTML.replace(' id="q5a-special-guide"', ""),
            "eyebrow": "STAT 8100 · Q5a",
            "heading": "Special guide: Understanding paired data",
            "aria": "Special guide: Understanding paired data",
        },
        "Q10e": {
            "content": Q10E_SPECIAL_GUIDE_HTML,
            "eyebrow": "STAT 8100 · Q10e",
            "heading": "Special guide: Cox regression for 28-day neonatal mortality",
            "aria": "Special guide: Cox regression for 28-day neonatal mortality",
        },
        "Q7": {
            "content": Q7_CHI_SQUARE_SPECIAL_GUIDE_HTML,
            "eyebrow": "STAT 8100 · Q7",
            "heading": "Special guide: Geophagy in pregnancy and maternal-newborn outcomes",
            "aria": "Special guide: Geophagy and chi-square analysis",
        },
    }
    if qid in special_guides:
        item = special_guides[qid]
        special_guide_html = (
            '<section class="card-section paired-guide-launch-section">'
            '<button type="button" class="paired-guide-launch" '
            'data-open-paired-guide aria-haspopup="dialog">' +
            ('Special guide with example/s <span aria-hidden="true">↗</span></button>' if qid == "Q7" else 'Open special guide <span aria-hidden="true">↗</span></button>') +
            '<div class="paired-guide-overlay" data-paired-guide-overlay hidden '
            'role="dialog" aria-modal="true" aria-label="' + html.escape(item["aria"]) + '">'
            '<div class="paired-guide-dialog"><header class="paired-guide-header">'
            '<div><p class="paired-guide-eyebrow">' + html.escape(item["eyebrow"]) + '</p>'
            '<h2>' + html.escape(item["heading"]) + '</h2></div>'
            '<button type="button" class="paired-guide-close" data-close-paired-guide '
            'aria-label="Close special guide">Close ✕</button></header>'
            '<div class="paired-guide-content">' + item["content"] + '</div></div></div></section>'
        )
    concept_table = ""
    if qid == "Q2a":
        rows = classification_rows(results)
        concept_table = (
            '<p class="setup-note">Use only the four options given in the question: '
            'nominal, ordinal, interval, ratio.</p>'
            '<section class="card-section"><h4>Measurement-scale classification table '
            '(verified against the supplied file)</h4><div style="overflow:auto"><table>'
            '<thead><tr>' + "".join(f"<th>{html.escape(h)}</th>" for h in
                                    ["Variable", "Scale", "Why", "Verified evidence"]) +
            '</tr></thead><tbody>' + "".join(
                "<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in row) + "</tr>"
                for row in rows
            ) + '</tbody></table></div></section>'
        )
    question_codes = "".join(_code_block(key) for key in QUESTION_CODE[qid])
    codes = question_codes or (
        '<p class="no-code">No code cell is required for this task.</p>'
    )
    if question_codes:
        codes = (
            '<p class="setup-note"><strong>Run setup first:</strong> '
            'the reusable setup cell registers datasets in <code>DATASETS</code> and creates '
            '<code>require_data()</code>, <code>record()</code> and the shared output helpers. Each question cell retrieves only its required dataset.</p>' + codes
        )
    verified_output = _verified_output(qid, results)
    verified_output_section = (
        '<section class="card-section">'
        '<h4>Verified results and visualisations from the executed notebook</h4>'
        + verified_output + '</section>'
        if verified_output else ""
    )
    badge_class = {
        "Code": "tag-code", "Interpretation": "tag-interp",
        "Conceptual": "tag-concept", "Calculation": "tag-calc",
        "Mixed": "tag-mixed", "Reporting": "tag-report",
    }.get(guide["classification"], "tag-mixed")
    card = f"""
    <details class="question-card" id="{html.escape(qid)}" data-qid="{html.escape(qid)}"
             data-classification="{html.escape(guide['classification'])}" open>
      <summary>
        <span class="qid">{html.escape(qid)}</span>
        <span class="qtitle">{html.escape(guide['title'])}</span>
        <span class="tag {badge_class}">{html.escape(guide['classification'])}</span>
        <span class="done-state" aria-label="Completion state">○</span>
      </summary>
      <div class="card-body">
        <section class="card-section">
          <h4>Practical requirement</h4>
          <p>{html.escape(_typeset_statistical_notation(guide['requirement']))}</p>
          <p class="muted"><strong>Jupyter action:</strong> {html.escape(_typeset_statistical_notation(guide['jupyter_action']))}</p>
          <p class="muted"><strong>Code required:</strong> {'Yes' if guide['code_required'] else 'No'}</p>
        </section>
        <section class="card-section">
          <h4>Learning guide — the ten questions answered</h4>
          <ol class="learning">{learned}</ol>
        </section>
        {calculation_guide_html}
        {special_guide_html}
        <section class="card-section">
          <h4>Code</h4>
          {codes}
        </section>
        {verified_output_section}
        <section class="card-section two-col">
          <div>
            <h4>Interpretation guidance</h4>
            <p>{html.escape(_typeset_statistical_notation(guide['interpretation']))}</p>
          </div>
          <div>
            <h4>Reporting guidance</h4>
            <p>{html.escape(_typeset_statistical_notation(guide['reporting']))}</p>
          </div>
        </section>
        <section class="card-section worked-report">
          <h4>Worked report — verified from the executed notebook</h4>
          <p>{html.escape(_typeset_statistical_notation(report['text']))}</p>
          <p class="muted"><strong>Verified source:</strong> {html.escape(report['source'])}</p>
          <p class="muted"><strong>Teaching note:</strong> {html.escape(report['teach'])}</p>
          
        </section>
        <section class="card-section">
          <h4>Common mistakes</h4>
          <p class="warning">{html.escape(_typeset_statistical_notation(guide['common_mistakes']))}</p>
        </section>
        <div class="card-actions">
          <a class="jump" href="#section-{html.escape(parent_question(qid))}">Notebook section {html.escape(parent_question(qid))}</a>
          <button class="mark-complete" type="button" data-qid="{html.escape(qid)}">Mark complete</button>
        </div>
      </div>
    </details>"""
    if concept_table:
        marker = '        <section class="card-section">\n          <h4>Common mistakes</h4>'
        card = card.replace(marker, "        " + concept_table + "\n" + marker, 1)
    return card


RESULTS_PLACEHOLDER = {}
JS_LABELS = {}


def _reject_json_constant(value):
    raise ValueError(f"Non-finite JSON value: {value}")


def _strict_load(path: Path) -> dict:
    return json.loads(
        path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant
    )


def _strict_json(value, **kwargs):
    """Serialize verified results without silently accepting non-finite values."""
    return json.dumps(value, ensure_ascii=False, allow_nan=False, **kwargs)


def _js_string(value):
    return json.dumps(value, ensure_ascii=False)


def _prepare_labels():
    global JS_LABELS
    JS_LABELS = {
        "copied": _js_string("Copied ✓"),
        "copy_failed": _js_string("Copy failed"),
        "copy_code": _js_string("Copy code"),
        "copy_cell": _js_string("Copy cell"),
        
        "completed": _js_string("Completed ✓"),
        "mark_complete": _js_string("Mark complete"),
        "progress": _js_string("{n} of {cards.length} subquestions marked complete."),
        "result_count": _js_string("{shown} of {cards.length} subquestions visible."),
    }


def build_html(results=None):
    if results is None:
        if not RESULTS_PATH.is_file():
            raise FileNotFoundError(
                "Verified results are required before building the companion. "
                "Run scripts/execute_stat8100_practical.py first."
            )
        results = _strict_load(RESULTS_PATH)
    if not results:
        raise ValueError("Refusing to build a companion with empty verified results.")
    global RESULTS_PLACEHOLDER
    RESULTS_PLACEHOLDER = results
    _prepare_labels()

    nav_rows = []
    for qid, guide in GUIDES.items():
        code_text = ("See " + ", ".join(QUESTION_CODE[qid])) if QUESTION_CODE[qid] else "Not required"
        nav_rows.append([
            qid, guide["requirement"], guide["classification"],
            guide["jupyter_action"], code_text, guide["output_to_inspect"],
            guide["interpretation"], guide["reporting"],
        ])

    nav_table_rows = "".join(
        "<tr>" + "".join("<td>" + html.escape(cell) + "</td>" for cell in row) + "</tr>"
        for row in nav_rows
    )

    index_links = "".join(
        f'<a href="#{html.escape(qid)}"><span>{html.escape(qid)}</span> '
        f'{html.escape(GUIDES[qid]["title"])}</a>'
        for qid in SUBQUESTION_ORDER
    )

    cards = []
    for qid in QUESTION_ORDER:
        cards.append(
            f'<h2 class="question-heading" id="section-{qid}">{qid}. '
            f'{html.escape(QUESTION_TITLES[qid])}</h2>'
        )
        for subid in SUBQUESTION_ORDER:
            prefix = subid[:len(qid)]
            if prefix != qid or (len(subid) > len(qid) and subid[len(qid)].isdigit()):
                continue
            cards.append(_guide_html(subid, results))

    templates = "".join(
        f'<details class="template-example"><summary>{html.escape(example["title"])}</summary>'
        f'<h5>Reusable pattern</h5><pre>{html.escape(_typeset_statistical_notation(example["pattern"]))}</pre>'
        f'<h5>Worked example from <a href="#{html.escape(example["qid"])}">{html.escape(example["qid"])}</a></h5>'
        f'<p class="worked-report">{html.escape(_typeset_statistical_notation(example["text"]))}</p>'
        f'<p class="muted"><strong>Verified source:</strong> {html.escape(example["source"])} · '
        f'<strong>Teaching note:</strong> {html.escape(example["teach"])}</p>'
        f'</details>'
        for example in worked_template_examples(results)
    )

    audit_html = "".join(
        f"<tr><th>{html.escape(a)}</th><td>{html.escape(b)}</td></tr>"
        for a, b in AUDIT_FACTS
    )
    hashes_html = "".join(
        f"<tr><th>{html.escape(name)}</th><td><code>{html.escape(digest)}</code></td></tr>"
        for name, digest in DATA_HASHES.items()
    )

    embedded_results = (_strict_json(results, sort_keys=True)
                        .replace("<", "\\u003c")
                        .replace("\u2028", "\\u2028")
                        .replace("\u2029", "\\u2029"))

    document = rf"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<script src="../js/extension-guard.js?v={EXTENSION_GUARD_QUERY}"></script>
<title>STAT 8100 Practical Companion</title>
<link rel="stylesheet" href="../vendor/katex/katex.min.css?v=2026.12.11-math-audit">
<script src="../vendor/katex/katex.min.js?v=2026.12.11-math-audit" defer></script>
<script src="../vendor/katex/auto-render.min.js?v=2026.12.11-math-audit" defer></script>
<style>
:root{{color-scheme:light;--navy:#082f6b;--blue:#0b4f8a;--gold:#d8a12a;--ink:#102238;--muted:#5c6b7d;--line:#d8e0ea;--bg:#f4f7fb;--card:#fff;--summary:#fbfdff;--subtle:#f1f5f9;--code:#0f172a;--code-head:#1e293b;--code-ink:#e2e8f0;--on-navy:#fff;--warning-bg:#fff8e8;--worked-bg:#f8fbff;--worked-line:#c8dcf2;--hover-bg:#eaf2fb;--progress-bg:#dbe4ef;--tag-code-bg:#e4f0ff;--tag-code-ink:#0b4f8a;--tag-concept-bg:#f3e9ff;--tag-concept-ink:#6b21a8;--tag-calc-bg:#e8f7ee;--tag-calc-ink:#166534;--tag-report-bg:#fff4d8;--tag-report-ink:#8a5a00}}
body[data-companion-theme="dark"]{{color-scheme:dark;--navy:#8ec5ff;--blue:#9ed0ff;--gold:#f2c14e;--ink:#eaf1f9;--muted:#b9c7d8;--line:#3b506a;--bg:#0b1220;--card:#111e30;--summary:#15243a;--subtle:#17263a;--code:#020617;--code-head:#0f172a;--code-ink:#e2e8f0;--on-navy:#0b1220;--warning-bg:#3b2f13;--worked-bg:#132842;--worked-line:#31547b;--hover-bg:#1d3554;--progress-bg:#23344a;--tag-code-bg:#15365a;--tag-code-ink:#bfdbfe;--tag-concept-bg:#352057;--tag-concept-ink:#e9d5ff;--tag-calc-bg:#16452c;--tag-calc-ink:#bbf7d0;--tag-report-bg:#4a3410;--tag-report-ink:#fde68a}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "Segoe UI",Arial,sans-serif;-webkit-text-size-adjust:100%;text-rendering:optimizeLegibility}}
a{{color:var(--blue)}}
header.top{{background:linear-gradient(135deg,#082f6b,#0d5b9f);color:#fff;padding:26px 28px 22px}}
header.top h1{{margin:0 0 6px;font-size:1.8rem}}
header.top p{{margin:4px 0;max-width:900px;color:#e7f0fb}}
.badge{{display:inline-block;border:1px solid #ffffff66;border-radius:999px;padding:3px 10px;font-size:.78rem;margin-right:8px}}
.header-actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}}
.header-actions a{{background:#fff;color:var(--navy);border-radius:8px;padding:8px 12px;font-weight:700;text-decoration:none}}
.layout{{display:grid;grid-template-columns:280px minmax(0,1fr);gap:22px;max-width:1500px;margin:0 auto;padding:22px}}
aside{{position:sticky;top:12px;align-self:start;max-height:calc(100vh - 24px);overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}}
aside h2{{font-size:1rem;margin:0 0 10px;text-transform:uppercase;letter-spacing:.08em;color:var(--navy)}}
aside nav a{{display:block;padding:6px 8px;border-radius:7px;text-decoration:none;color:var(--ink);font-size:.88rem}}
aside nav a:hover{{background:var(--hover-bg)}}
aside nav a span{{display:inline-block;min-width:42px;font-weight:800;color:var(--blue)}}
main{{min-width:0}}
.panel{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:20px}}
.search-row{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
input[type=search]{{flex:1;min-width:220px;padding:11px 13px;border:1px solid var(--line);border-radius:9px;font-size:1rem}}
.chip{{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:7px 12px;cursor:pointer;font-size:.85rem}}
.chip.active{{background:var(--navy);color:var(--on-navy);border-color:var(--navy)}}
.progress-line{{height:12px;border-radius:999px;background:var(--progress-bg);overflow:hidden;margin:12px 0 6px}}
.progress-fill{{height:100%;width:0;background:linear-gradient(90deg,var(--navy),var(--blue));transition:width .2s}}
.muted{{color:var(--muted)}}
.question-heading{{margin:28px 0 10px;color:var(--navy);font-size:1.35rem;border-bottom:2px solid var(--line);padding-bottom:7px}}
.question-card{{background:var(--card);border:1px solid var(--line);border-radius:13px;margin:10px 0;overflow:hidden}}
.question-card[hidden]{{display:none}}
.question-card>summary{{cursor:pointer;padding:14px 16px;display:flex;gap:10px;align-items:center;list-style:none;background:var(--summary);color:var(--ink)}}
.question-card>summary::-webkit-details-marker{{display:none}}
.qid{{font-weight:800;color:var(--navy);min-width:46px}}
.qtitle{{flex:1;font-weight:650}}
.tag{{font-size:.72rem;border-radius:999px;padding:3px 9px;font-weight:700;white-space:nowrap}}
.tag-code,.tag-mixed{{background:var(--tag-code-bg);color:var(--tag-code-ink)}}
.tag-concept,.tag-interp{{background:var(--tag-concept-bg);color:var(--tag-concept-ink)}}
.tag-calc{{background:var(--tag-calc-bg);color:var(--tag-calc-ink)}}
.tag-report{{background:var(--tag-report-bg);color:var(--tag-report-ink)}}
.done-state{{color:var(--gold);font-size:1.2rem}}
.card-body{{border-top:1px solid var(--line);padding:4px 16px 16px}}
.card-section{{padding:12px 0;border-bottom:1px solid var(--line)}}
.card-section:last-of-type{{border-bottom:0}}
.card-section h4{{margin:0 0 8px;font-size:.92rem;text-transform:uppercase;letter-spacing:.06em;color:var(--navy)}}
.card-section p{{margin:6px 0}}
.learning{{margin:0;padding-left:22px}}
.learning li{{margin:4px 0}}
.two-col{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}
.warning{{background:var(--warning-bg);color:var(--ink);border-left:4px solid var(--gold);padding:9px 12px;border-radius:6px}}
.worked-report{{background:var(--worked-bg);color:var(--ink);border:1px solid var(--worked-line);border-left:4px solid var(--blue);border-radius:8px;padding:11px 13px}}
.worked-report p:first-of-type{{margin-top:0}}

.calculation-guide{{margin:18px 0!important;padding:16px!important;background:var(--summary);border:1px solid var(--worked-line);border-radius:12px}}
.calculation-guide>h4{{font-size:1rem!important;letter-spacing:.04em!important;margin-bottom:12px!important}}
.calculation-steps{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:14px 0}}
.calculation-step{{min-width:0;padding:14px 15px;background:var(--card);border:1px solid var(--line);border-radius:10px;box-shadow:0 1px 2px #0000000a}}
.calculation-step h5{{margin:0 0 9px;color:var(--navy);font-size:.92rem;line-height:1.4}}
.calculation-step p{{margin:9px 0;line-height:1.7}}
.equation-panel{{display:flex;flex-direction:column;gap:9px;margin:12px 0;padding:13px 15px;background:var(--subtle);border:1px solid var(--line);border-radius:9px}}
.equation-line{{display:flex;align-items:baseline;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:5px 0;border-bottom:1px solid var(--line);line-height:1.55}}
.equation-line:last-child{{border-bottom:0}}
.equation-line span{{color:var(--muted);font-size:.88rem}}
.equation-line strong{{font-size:1rem;font-variant-numeric:tabular-nums}}
.equation-main{{align-items:center;text-align:center;padding:18px}}
.equation-main strong{{font-size:1.35rem;letter-spacing:.01em}}
.equation-main span{{font-size:.86rem;color:var(--muted)}}
.calculation-takeaway{{margin-top:14px;padding:13px 15px;background:var(--tag-calc-bg);color:var(--ink);border-left:4px solid var(--blue);border-radius:8px;line-height:1.7}}
.calculation-guide .table-wrap{{margin:12px 0}}
.calculation-guide table{{min-width:0;width:100%}}
.calculation-guide th,.calculation-guide td{{padding:9px 11px}}
@media(max-width:760px){{
 .calculation-guide{{padding:11px!important}}
 .calculation-steps{{grid-template-columns:minmax(0,1fr);gap:11px}}
 .calculation-step{{padding:12px}}
 .equation-panel{{padding:11px}}
 .equation-line{{align-items:flex-start;flex-direction:column;gap:3px}}
 .equation-main strong{{font-size:1.18rem}}
 .calculation-guide th,.calculation-guide td{{padding:7px 8px}}
}}

.template-example{{border:1px solid var(--line);border-radius:9px;padding:10px 12px;margin:10px 0;background:var(--card)}}
.template-example h5{{margin:12px 0 5px;color:var(--navy);font-size:.86rem;text-transform:uppercase;letter-spacing:.05em}}
.code-wrap{{border-radius:10px;overflow:hidden;background:var(--code);border:1px solid #334155;color-scheme:dark;scrollbar-color:#475569 var(--code)}}
.code-head{{display:flex;justify-content:space-between;align-items:center;padding:8px 12px;background:var(--code-head);color:#dbeafe;font-size:.82rem}}
.code-head code{{color:#fff}}
.copy-code{{background:#1d4ed8;color:#fff;border:0;border-radius:6px;padding:5px 9px;cursor:pointer;font-size:.78rem}}
pre{{margin:0;overflow:auto;white-space:pre;tab-size:4;overscroll-behavior-x:contain}}
.code-wrap pre{{padding:13px;max-height:420px}}
pre code{{display:block;min-width:max-content;padding-right:16px;font:13px/1.5 "Cascadia Code","Consolas","SFMono-Regular",monospace;color:var(--code-ink)}}
.code-line::before{{content:attr(data-line);display:inline-block;width:2.4em;margin-right:1em;text-align:right;color:#64748b;user-select:none;-webkit-user-select:none;font-weight:400}}
.verified-output-wrap{{margin-top:8px}}.notebook-output-toggle{{display:inline-flex;align-items:center;gap:6px;padding:6px 11px;border:1px solid var(--line);border-radius:7px;background:var(--panel);color:var(--ink);font:inherit;font-size:12px;font-weight:700;line-height:1.2;cursor:pointer}}.notebook-output-toggle:hover{{border-color:var(--blue);filter:brightness(1.06)}}.notebook-output-toggle:focus-visible{{outline:3px solid var(--blue);outline-offset:2px}}.verified-output[hidden]{{display:none!important}}.verified-output{{display:block;margin-top:9px;padding:13px;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:9px;background:var(--panel);color:var(--ink);max-height:560px;overflow:auto}}.verified-output-metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:8px;margin:8px 0 12px}}.verified-output-metric{{display:flex;flex-direction:column;gap:5px;min-width:0;padding:10px;border:1px solid var(--line);border-radius:8px;background:var(--card)}}.verified-output-metric span{{font-size:11px;color:var(--muted)}}.verified-output-metric strong{{font-size:14px;color:var(--navy);overflow-wrap:anywhere}}.verified-output-subsection{{margin:10px 0 14px}}.verified-output-subsection h5{{margin:0 0 7px;color:var(--navy);font-size:.88rem}}.verified-output-table-wrap{{width:100%;overflow:auto;margin:7px 0 12px}}.verified-output-table{{width:100%;border-collapse:collapse;font-size:.82rem}}.verified-output-table th,.verified-output-table td{{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top;white-space:normal;overflow-wrap:anywhere}}.verified-output-table th{{background:var(--subtle);color:var(--navy)}}.verified-output-table tbody tr:nth-child(even){{background:var(--hover-bg)}}.verified-output-figure{{margin:10px 0 14px;padding:10px;border:1px solid var(--line);border-radius:9px;background:var(--card)}}.verified-output-figure img{{display:block;width:auto;max-width:100%;height:auto;max-height:420px;margin:auto}}.verified-output-figure figcaption{{margin-top:7px;text-align:center;font-size:.78rem;color:var(--muted)}}
.no-code{{color:var(--muted);font-style:italic}}
.card-actions{{display:flex;gap:12px;align-items:center;margin-top:12px}}
.jump{{font-size:.85rem}}
.mark-complete{{margin-left:auto;background:var(--navy);color:var(--on-navy);border:0;border-radius:8px;padding:8px 12px;cursor:pointer;font-weight:700}}
details>summary{{cursor:pointer;font-weight:700;color:var(--navy)}}
details pre{{background:var(--subtle);color:var(--ink);border-radius:8px;padding:10px;margin-top:8px}}
table{{border-collapse:collapse;width:100%;font-size:.88rem}}
th,td{{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}}
th{{background:var(--subtle);color:var(--navy)}}
code{{font-family:"Cascadia Code",Consolas,monospace}}
.tok-comment{{color:#7dd3fc;font-style:italic}}
.tok-string{{color:#fbbf24}}
.tok-keyword{{color:#c084fc;font-weight:600}}
.tok-number{{color:#86efac}}
.tok-function{{color:#93c5fd}}
.tok-builtin{{color:#f472b6}}
.tok-variable{{color:#e2e8f0}}
.tok-operator{{color:#94a3b8}}
.code-actions{{display:flex;gap:7px;flex-wrap:wrap;justify-content:flex-end}}
.code-prereq{{font-size:.74rem;font-weight:600;color:#cfe0f7}}

.setup-note{{margin:0 0 10px;padding:8px 11px;border-left:4px solid var(--gold);background:var(--subtle);border-radius:6px;color:var(--muted);font-size:.88rem}}
.theme-switch{{display:flex;gap:6px;align-items:center;margin-left:auto}}
.theme-switch button{{background:#ffffff22;color:#fff;border:1px solid #ffffff66;border-radius:999px;padding:5px 11px;cursor:pointer;font-size:.78rem;font-weight:700}}
.theme-switch button.active{{background:#fff;color:var(--navy)}}
body[data-companion-theme="dark"] .theme-switch button{{background:#ffffff14;color:#eaf1f9;border-color:#ffffff44}}
body[data-companion-theme="dark"] .theme-switch button.active{{background:#eaf1f9;color:#0b1220}}
.paired-guide-launch-section{{padding:16px 0!important;border-bottom:0!important}}.paired-guide-launch{{display:inline-flex;align-items:center;gap:7px;background:#4c1d95;color:#fff;border:1px solid #6d28d9;border-radius:8px;padding:8px 13px;font-size:.9rem;font-weight:600;cursor:pointer;box-shadow:0 2px 7px #2e106522;transition:background .15s,transform .15s}}.paired-guide-launch:hover{{background:#5b21b6;transform:translateY(-1px)}}.special-guide-tab{{display:inline-flex;align-items:center;background:#4c1d95;color:#fff!important;border:1px solid #6d28d9;border-radius:7px;padding:5px 10px;font-size:.78rem;font-weight:600;text-decoration:none;cursor:pointer}}.special-guide-tab:hover{{background:#5b21b6}}.special-guide-tab:focus-visible{{outline:3px solid #c4b5fd;outline-offset:3px}}.paired-guide-launch:focus-visible,.paired-guide-close:focus-visible{{outline:3px solid #c4b5fd;outline-offset:3px}}.paired-guide-overlay[hidden]{{display:none!important}}.paired-guide-overlay{{position:fixed;inset:0;z-index:10000;background:rgba(5,8,20,.88);display:flex;align-items:stretch;justify-content:stretch}}.paired-guide-dialog{{width:100%;height:100%;height:100dvh;overflow:auto;background:var(--bg);color:var(--ink);overscroll-behavior:contain}}.paired-guide-header{{position:sticky;top:0;z-index:2;display:flex;align-items:center;justify-content:space-between;gap:18px;padding:14px clamp(16px,4vw,48px);background:#241044;color:#fff;border-bottom:1px solid #6d28d9}}.paired-guide-header h2{{margin:0;font-size:clamp(1.1rem,2vw,1.55rem);color:#fff}}.paired-guide-eyebrow{{margin:0 0 3px;color:#d8b4fe;font-size:.76rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase}}.paired-guide-close{{flex:none;background:#fff;color:#32145f;border:0;border-radius:9px;padding:10px 15px;font-weight:800;cursor:pointer}}.paired-guide-content{{max-width:1120px;margin:0 auto;padding:clamp(18px,4vw,48px)}}.paired-guide-content .paired-special-guide{{border:0;padding:0}}.paired-guide-content h5{{margin-top:26px}}.paired-guide-content table{{margin:12px 0}}@media(max-width:600px){{.paired-guide-header{{align-items:flex-start;padding:12px}}.paired-guide-close{{padding:8px 10px}}.paired-guide-content{{padding:16px}}
}}
@media(prefers-contrast:more){{
  .card-section,.question-card,.panel,aside{{border-width:2px}}
  .muted{{color:var(--ink)}}
  .tok-comment{{color:#bae6fd}}
  .tok-string{{color:#fde68a}}
  .tok-keyword{{color:#f5d0fe;font-weight:700}}
  .tok-number{{color:#bbf7d0}}
  .tok-function{{color:#bfdbfe}}
  .tok-builtin{{color:#fbcfe8}}
  .tok-variable{{color:#fff}}
  .tok-operator{{color:#e2e8f0}}
}}
@media(forced-colors:active){{
  .code-wrap,.verified-output,.warning,.worked-report,.question-card,.panel,aside{{border:1px solid CanvasText!important}}
  .copy-code,.chip,.mark-complete,.theme-switch button{{border:1px solid ButtonText!important}}
  pre code{{color:CanvasText!important;forced-color-adjust:auto}}
  .tok-comment{{color:GrayText!important;forced-color-adjust:auto}}
  .tok-string{{color:LinkText!important;forced-color-adjust:auto}}
  .tok-keyword{{color:Highlight!important;forced-color-adjust:auto}}
  .tok-number{{color:ButtonText!important;forced-color-adjust:auto}}
  .tok-function{{color:HighlightText!important;forced-color-adjust:auto}}
  .tok-builtin{{color:LinkText!important;forced-color-adjust:auto}}
  .tok-variable,.tok-operator{{color:CanvasText!important;forced-color-adjust:auto}}
  .done-state{{color:CanvasText!important}}
}}
footer{{max-width:1500px;margin:0 auto;padding:20px 22px 40px;color:var(--muted);font-size:.86rem}}
@media(max-width:960px){{.layout{{grid-template-columns:1fr}}aside{{position:static;max-height:none}}.two-col{{grid-template-columns:1fr}}header.top{{padding:20px}}.code-actions{{justify-content:flex-start}}}}
</style>
</head>
<body data-companion-theme="light">
<header class="top">
  <h1>STAT 8100 Biostatistics &amp; Epidemiology Practical Companion</h1>
  <div class="theme-switch" aria-label="Companion theme">
    <button type="button" data-companion-theme-btn="light" class="active">White</button>
    <button type="button" data-companion-theme-btn="dark">Dark</button>
  </div>
  <div class="header-actions">
    <a href="./stat8100_biostatistics_epidemiology_practical.ipynb" download>Download the notebook</a>
    <a href="./stat8100_practical_results.json" download>Download verified results</a>
    <a href="#nav-table">Jump to full navigation table</a>
  </div>
</header>
<div class="layout">
  <aside>
    <h2>Practical index</h2>
    <nav>{index_links}</nav>
  </aside>
  <main>
    <section class="panel">
      <div class="search-row">
        <input id="search" type="search" placeholder="Search all questions, code and guidance…" aria-label="Search practical">
        <button class="chip active" data-filter="all" type="button">All</button>
        <button class="chip" data-filter="Code" type="button">Code</button>
        <button class="chip" data-filter="Calculation" type="button">Calculation</button>
        <button class="chip" data-filter="Mixed" type="button">Mixed</button>
        <button class="chip" data-filter="Conceptual" type="button">Conceptual</button>
        <button class="chip" data-filter="Interpretation" type="button">Interpretation</button>
      </div>
      <div class="progress-line"><div class="progress-fill" id="progress-fill"></div></div>
      <p class="muted" id="progress-text">0 of 28 subquestions marked complete.</p>
      <p class="muted" id="result-count"></p>
      <p class="muted"><strong>Before running question code:</strong> run the <a href="#setup-cell">Initialise and upload datasets cell</a> once, select your CSV or Excel files in its browser uploader, then run Q1–Q10 in any order. The uploaded datasets remain registered in the same kernel.</p>
      <p class="muted"><strong>Output actions:</strong> inside JupyterLab, every code cell and every output block has a green <strong>Copy</strong> button and a blue <strong>Export</strong> button. Plots export as PNG, tables as CSV, printed text as TXT, and code cells as PY. Q2(c) code and its printed summary are both covered.</p>
    </section>

    <section class="panel">
      <h2>Data audit completed before implementation</h2>
      <table>{audit_html}</table>
      <h3>Source fingerprints</h3>
      <table>{hashes_html}</table>
      <p class="muted">The supplied Drive files and bundled sample files have identical LF-normalised content. These are simulated teaching datasets, not real patient records.</p>
    </section>

    <section class="panel" id="nav-table">
      <h2>Required navigation table — every subquestion</h2>
      <div style="overflow:auto">
      <table>
        <thead><tr><th>Question/Subquestion</th><th>Practical requirement</th><th>Task classification</th><th>Jupyter action</th><th>Code</th><th>Output to inspect</th><th>Interpretation guidance</th><th>Reporting guidance</th></tr></thead>
        <tbody>{nav_table_rows}</tbody>
      </table>
      </div>
    </section>

    <section class="panel" id="setup-cell">
      <h2>Initialise and upload datasets</h2>
      {_code_block('setup')}
    </section>

    {''.join(cards)}

    <section class="panel" id="reporting-templates">
      <h2>Reporting templates with worked verified examples</h2>
      <p class="muted">Each generic pattern keeps placeholders as a reusable sentence frame. Directly underneath, a worked example fills every placeholder with values from the executed notebook; the same examples also appear in the individual question cards.</p>
      {templates}
    </section>

    <section class="panel">
      <h2>Limitations</h2>
      <ul>
        <li>Fixed-seed simulated teaching data; no real patient records.</li>
        <li>The recorded <code>preterm</code> flag differs from literal decimal <code>gest_age &lt; 37</code> for nine records and is used as the primary outcome.</li>
        <li>Survival analysis uses statsmodels plus a transparent log-rank implementation; <code>lifelines</code> is unavailable. The PH check is an approximate Python Schoenfeld-residual screen, not a definitive proportional-hazards test.</li>
        <li>Observational associations are not causal effects.</li>
      </ul>
    </section>
  </main>
</div>
<footer>STAT 8100 companion · generated from the same verified code cells as the delivered Jupyter notebook.</footer>
<script type="application/json" id="verified-results">{embedded_results}</script>
<script>
(function(){{
  const cards=[...document.querySelectorAll('.question-card')];
  const search=document.getElementById('search');
  const chips=[...document.querySelectorAll('.chip')];
  const fill=document.getElementById('progress-fill');
  const ptext=document.getElementById('progress-text');
  const count=document.getElementById('result-count');
  const KEY='mnh-stat8100-progress-v1';
  let done={{}};
  try{{done=JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch(e){{done={{}}}}

  function saveProgress(){{try{{localStorage.setItem(KEY,JSON.stringify(done))}}catch(e){{}}}}
  function paintProgress(){{
    cards.forEach(c=>{{
      const on=!!done[c.dataset.qid];
      c.querySelector('.done-state').textContent=on?'●':'○';
      c.querySelector('.mark-complete').textContent=on?{JS_LABELS['completed']}:{JS_LABELS['mark_complete']};
    }});
    const n=Object.keys(done).filter(k=>cards.some(c=>c.dataset.qid===k)).length;
    fill.style.width=(n/cards.length*100)+'%';
    ptext.textContent={JS_LABELS['progress']}.replace('{{n}}',n).replace('{{cards.length}}',cards.length);
  }}
  function openPairedGuide(overlay, trigger){{
    if(!overlay) return;
    overlay.hidden=false;
    document.body.style.overflow='hidden';
    overlay._pairedGuideTrigger=trigger||null;
    const close=overlay.querySelector('[data-close-paired-guide]');
    if(close) close.focus();
  }}
  function closePairedGuide(overlay){{
    if(!overlay) return;
    overlay.hidden=true;
    document.body.style.overflow='';
    if(overlay._pairedGuideTrigger) overlay._pairedGuideTrigger.focus();
  }}
  document.querySelectorAll('[data-open-paired-guide]').forEach(trigger=>{{
    const overlay=trigger.closest('.question-card')?.querySelector('[data-paired-guide-overlay]');
    trigger.addEventListener('click',()=>openPairedGuide(overlay,trigger));
    const close=overlay&&overlay.querySelector('[data-close-paired-guide]');
    if(close) close.addEventListener('click',()=>closePairedGuide(overlay));
    if(overlay) overlay.addEventListener('click',event=>{{
      if(event.target===overlay) closePairedGuide(overlay);
    }});
  }});
  document.addEventListener('keydown',event=>{{
    if(event.key==='Escape'){{
      const overlay=document.querySelector('[data-paired-guide-overlay]:not([hidden])');
      if(overlay) closePairedGuide(overlay);
    }}
  }});

  function highlight(code){{
    const source=code.textContent;
    // Tokens deliberately stop at newlines so every source line can be wrapped
    // in its own span. textContent remains the exact executable Python source;
    // Pseudo-element line numbers are never copied.
    const pattern=/(#.*$|\x22\x22\x22[^\n]*?\x22\x22\x22|'''[^'\n]*?'''|\x22(?:\\.|[^\x22\\\n])*\x22|'(?:\\.|[^'\\\n])*'|\b(?:import|from|as|def|return|for|in|if|else|elif|while|try|except|finally|with|class|lambda|None|True|False|and|or|not|is|pass|break|continue|global|nonlocal|yield|assert|del|raise|async|await)\b|\b(?:print|len|range|int|float|str|bool|list|dict|set|tuple|sum|min|max|abs|round|sorted|enumerate|zip|isinstance|type|open|super)\b|\b[A-Za-z_]\w*(?=\s*\()|[-+*/%=<>!&|^~]+|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b|\b[A-Za-z_]\w*\b)/gm;
    const keyword=/^(?:import|from|as|def|return|for|in|if|else|elif|while|try|except|finally|with|class|lambda|None|True|False|and|or|not|is|pass|break|continue|global|nonlocal|yield|assert|del|raise|async|await)$/;
    const builtin=/^(?:print|len|range|int|float|str|bool|list|dict|set|tuple|sum|min|max|abs|round|sorted|enumerate|zip|isinstance|type|open|super)$/;
    const fragment=document.createDocumentFragment();
    let lineNo=1;
    let line=document.createElement('span');
    line.className='code-line';
    line.dataset.line=String(lineNo);
    function appendText(value){{
      value.split('\n').forEach((part,index)=>{{
        if(index>0){{
          line.appendChild(document.createTextNode('\n'));
          fragment.appendChild(line);
          line=document.createElement('span');
          line.className='code-line';
          line.dataset.line=String(++lineNo);
        }}
        if(part)line.appendChild(document.createTextNode(part));
      }});
    }}
    let last=0;let match;
    while((match=pattern.exec(source))!==null){{
      appendText(source.slice(last,match.index));
      const token=match[0];
      let cls='tok-variable';
      if(token.startsWith('#'))cls='tok-comment';
      else if(token[0]==='\x22'||token[0]==="'"||token.startsWith('\x22\x22\x22')||token.startsWith("'''"))cls='tok-string';
      else if(keyword.test(token))cls='tok-keyword';
      else if(builtin.test(token))cls='tok-builtin';
      else if(/^[A-Za-z_]\w*$/.test(token))cls='tok-function';
      else if(/^[-+*/%=<>!&|^~]+$/.test(token))cls='tok-operator';
      else if(/^\d/.test(token))cls='tok-number';
      const span=document.createElement('span');
      span.className=cls;
      span.textContent=token;
      line.appendChild(span);
      last=pattern.lastIndex;
    }}
    appendText(source.slice(last));
    fragment.appendChild(line);
    code.replaceChildren(fragment);
  }}
  document.querySelectorAll('pre code.language-python').forEach(highlight);

  let active='all';
  function filter(){{
    const term=(search.value||'').toLowerCase().trim();
    let shown=0;
    cards.forEach(card=>{{
      const matchesText=!term||card.textContent.toLowerCase().includes(term);
      const matchesTag=active==='all'||card.dataset.classification===active;
      const visible=matchesText&&matchesTag;
      card.hidden=!visible;
      if(visible)shown++;
    }});
    count.textContent={JS_LABELS['result_count']}.replace('{{shown}}',shown).replace('{{cards.length}}',cards.length);
  }}
  search.addEventListener('input',filter);
  chips.forEach(chip=>chip.addEventListener('click',()=>{{
    chips.forEach(c=>c.classList.remove('active'));
    chip.classList.add('active');active=chip.dataset.filter;filter();
  }}));
  function fallbackCopy(text){{
    const area=document.createElement('textarea');
    area.value=text;
    area.setAttribute('readonly','');
    area.style.position='fixed';
    area.style.top='0';
    area.style.left='-9999px';
    document.body.appendChild(area);
    area.select();
    area.setSelectionRange(0,area.value.length);
    let copied=false;
    try{{copied=document.execCommand('copy')}}catch(e){{}}
    area.remove();
    if(!copied)throw new Error('Clipboard unavailable');
  }}
  async function copyText(text,btn,label){{
    let copied=false;
    try{{await navigator.clipboard.writeText(text);copied=true}}catch(e){{}}
    if(!copied){{try{{fallbackCopy(text);copied=true}}catch(e){{}}}}
    btn.textContent=copied?{JS_LABELS['copied']}:{JS_LABELS['copy_failed']};
    setTimeout(()=>btn.textContent=label,1400);
  }}
  document.querySelectorAll('.copy-code').forEach(btn=>btn.addEventListener('click',async()=>{{
    const code=btn.closest('.code-wrap').querySelector('pre code');
    const label=btn.textContent;
    await copyText(code.textContent,btn,label);
  }}));
    const themeKey='mnh-stat8100-theme-v2';
  let theme='light';
  try{{theme=localStorage.getItem(themeKey)||'light'}}catch(e){{}}
  function paintTheme(){{
    document.body.dataset.companionTheme=theme;
    document.querySelectorAll('[data-companion-theme-btn]').forEach(b=>{{
      b.classList.toggle('active',b.dataset.companionThemeBtn===theme);
    }});
  }}
  document.querySelectorAll('[data-companion-theme-btn]').forEach(b=>b.addEventListener('click',()=>{{
    theme=b.dataset.companionThemeBtn;
    try{{localStorage.setItem(themeKey,theme)}}catch(e){{}}
    paintTheme();
  }}));
  paintTheme();
  document.querySelectorAll('.notebook-output-toggle').forEach(button=>button.addEventListener('click',()=>{{
    const output=document.getElementById(button.getAttribute('aria-controls'));
    if(!output)return;
    const open=output.hidden;
    output.hidden=!open;
    button.textContent=open?'▼ Hide results':'▶ View results & figures';
    button.setAttribute('aria-expanded',String(open));
  }}));
  document.querySelectorAll('.mark-complete').forEach(btn=>btn.addEventListener('click',()=>{{
    const id=btn.dataset.qid;
    if(done[id])delete done[id];else done[id]=true;
    saveProgress();paintProgress();
  }}));
  paintProgress();filter();
}})();
</script>

<script src="./js/code-edit-config.js?v={CODE_EDIT_QUERY}"></script>
<script src="./js/brm-reader.js?v=2026.12.07-brm-voices-v2"></script>
<script src="./js/code-edit.js?v={CODE_EDIT_QUERY}"></script>
<script>document.addEventListener("DOMContentLoaded",function(){{if(window.renderMathInElement){{window.renderMathInElement(document.body,{{delimiters:[{{left:"\\[",right:"\\]",display:true}},{{left:"\\(",right:"\\)",display:false}}],throwOnError:false}});}}}});</script>
</body>
</html>
"""
    _atomic_write_text(HTML_PATH, document)
    if results:
        _atomic_write_text(
            RESULTS_PATH, _strict_json(results, indent=2, sort_keys=True) + "\n"
        )
    return HTML_PATH


if __name__ == "__main__":
    if "--html-only" in sys.argv:
        print("HTML:", build_html())
    else:
        print("Notebook:", build_notebook())
        print("HTML:", build_html())
