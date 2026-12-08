# STAT 8100 reusable setup and adaptive uploader upgrade

**Status:** implemented, rebuilt, tested, and smoke-verified on the current upstream
repository.

**Base:** `https://github.com/majaliwamin/MNH-Smart-Calendar-v13` at `main`
commit `8eaa500` ("Regenerate verified STAT 8100 companion resources"). The
earlier work targeted a stale local checkout at `96b15dd`; this report and the
delivered artifacts are based only on `8eaa500`.

---

## 1. What changed

The setup cell in `scripts/stat8100_code_cells.py` (`CODE["setup"]`) is still one
inline, self-contained cell, but it now provides a complete reusable data layer:

- a dataset registry with canonical names and aliases;
- explicit, isolated dataset access (`require_data`, `require_columns`);
- an adaptive uploader (ipywidgets, Colab, local desktop dialog, direct paths);
- CSV / XLSX / XLS / Parquet readers with actionable error guidance;
- question-code normalisation and de-duplicated result/progress records;
- metadata, summary, listing and removal helpers;
- result export and Q4-compatible table/figure/report helpers.

The generated notebook, companion HTML and verified results JSON were rebuilt
with `scripts/execute_stat8100_practical.py`. The `site/` mirrors are again
byte-identical to the `frontend/` artifacts, matching the upstream invariant.

### Public interface preserved

All of these names still exist and keep their upstream behaviour:

`dataframes`, `DATASET_METADATA`, `df`, `_active_name`, `register_dataset()`,
`add_data()`, `require_data()`, `load_data()`, `pick_data()`, `list_data()`,
`dataset_summary()`, `remove_data()`, `QUESTION_IDS`, `PROGRESS`, `RESULTS`,
`set_questions()`, `record()`, `mark_done()`, `mark_pending()`,
`show_progress()`, `show_publication_table()`, `show_output()`, `jsonable()`,
`export_results()`, `q4_table_actions()`, `q4_figure_actions()`,
`q4_report_actions()`.

The existing question cells are untouched and still call `require_data("anc")`,
`require_data("bp")` and `require_data("survival")`.

---

## 2. Compatibility report

| Environment | Preferred mechanism | Result |
| --- | --- | --- |
| JupyterLab | `ipywidgets.FileUpload` (multi-file) | Supported |
| Classic Jupyter Notebook | `ipywidgets.FileUpload` (multi-file) | Supported |
| VS Code notebooks | widget when the ipywidgets renderer is enabled; otherwise direct paths | Supported |
| Google Colab | `google.colab.files.upload()` | Supported when Colab is present |
| Local Windows / Linux / macOS | widget, then Tk file dialog, then direct paths | Supported |
| Remote or headless kernel | browser-side widget upload; no desktop dialog | Supported |
| Plain Python (no IPython) | `load_data(path)` / `load_data([paths])` | Supported |
| Parquet | needs `pyarrow` (or another engine) | Clear install guidance |
| Excel `.xlsx` / `.xls` | `openpyxl` / `xlrd` | Clear install guidance |

`setup` detects the frontend (`colab`, `vscode`, `jupyter`, `terminal`) and
prints `uploader_status()` diagnostics. If `ipywidgets` is missing, the cell
still runs and tells the user to install it or use a direct path.

No paid service, API key or network request is required by any question cell.

---

## 3. Dataset-isolation report

### Registry and aliases

The upstream registry keys remain the canonical storage keys:

| Registry key | File | Canonical alias |
| --- | --- | --- |
| `anc` | `anc_cohort.csv` | `anc_cohort` |
| `bp` | `bp_paired.csv` | `bp_paired` |
| `survival` | `postpartum_survival.csv` | `postpartum_survival` |

Aliases also accept the file names (`anc_cohort.csv`), short spellings and a
few descriptive aliases (`antenatal`, `blood_pressure`, `readmission`, `surv`).
Every alias resolves to one registry entry; aliases never create duplicate
datasets.

### Isolation guarantee

`require_data(name)` always returns exactly the named dataset. It never falls
back to the active `df`:

```text
Active dataset: survival (500, 6)
active: survival
require_data('anc_cohort') shape: (400, 14)
require_data('postpartum_survival') shape: (500, 6)
df is active survival: True
anc/bp/survival variable objects: [(400, 14), (60, 3), (500, 6)]
```

`register_dataset(..., activate=False)` and the uploader do not silently change
the active dataset. Only `set_active()` / `pick_data(activate=True)` change
`df`. Removing one dataset leaves the others intact.

### Column validation

`require_columns(dataset, columns)` names the dataset, the missing columns and
the available columns:

```text
Dataset 'anc_cohort' is missing required column(s): ['made_up_column'].
Available columns: ['id', 'facility_type', 'age', 'parity', 'education', 'bmi',
'anc_visits', 'iptp3', 'hb', 'anaemia', 'preterm', 'gest_age', 'birthweight',
'low_bw']
```

`schema` checks during registration reject header-only tables, missing or
`Unnamed:` headers, duplicate column names, and missing required dataset
columns. Uploading the wrong file under a known name cannot quietly replace or
alias another dataset.

The audit cell was updated to tolerate arbitrary uploaded dataset names while
still producing the upstream audit columns.

---

## 4. Question-code report

`normalise_question_code()` (also exported as `normalize_question_code`) maps
spelling variants to one canonical key:

```text
normalise 'Q9(c)'  -> 'Q9c'
normalise 'Q9c'    -> 'Q9c'
normalise 'Q9_c'   -> 'Q9c'
normalise 'Q9-a'   -> 'Q9a'
normalise 'Q10(f)' -> 'Q10f'
normalise 'Audit'  -> 'Audit'
```

Rules verified by tests:

- `Q9(c)`, `Q9c` and `Q9_c` are the same key.
- `Q9a`, `Q9b`, `Q9c`, `Q9d` remain distinct; `Q9` is not merged into `Q9c`.
- `Q1` and `Q10` remain distinct (no naive string prefix comparison).
- Non-question keys such as `Audit` pass through unchanged.
- `record("Q9(c)", ...)` followed by `record("Q9_c", ...)` leaves exactly one
  key, `RESULTS["Q9c"]`, with the latest value (replace, not duplicate).
- `mark_done("Q9c")` records both `Q9c` and its parent `Q9`; `mark_pending`
  reverses only the intended subquestion and its parent state.
- Question IDs are independent of dataset IDs: aliases such as `anc_cohort`
  never participate in question normalisation.

`set_questions(["Q1", "Q3", "Q3(b)", "Q9"])` normalises to `["Q1", "Q3", "Q9"]`
and changes the progress denominator without touching stored results.

The executed notebook still produces the 27 verified result groups
(`Q1a … Q10f`, `Audit`).

---

## 5. Adaptive uploader report

- Multiple files and single files, through `widgets.FileUpload(multiple=True)`.
- Accepted formats: `.csv`, `.xlsx`, `.xls`, `.parquet`.
- Each selected file is validated and registered independently. A failure is
  reported with the file name and exception type; successful files in the same
  selection are kept.
- Duplicate selections of the same dataset are refused rather than
  overwriting silently.
- Empty files, unsupported extensions, header-only tables, duplicate headers and
  missing required columns produce explicit messages.
- `load_data()` accepts one path, several paths, or a directory of supported
  files. A name collision registers `name_2` instead of overwriting.
- `upload_data()` uses Colab upload when available, otherwise the ipywidgets
  panel, otherwise a Tk dialog, otherwise raises guidance to use
  `load_data('path/to/file.csv')`.
- Cancelling a dialog leaves the registry unchanged.
- Missing optional dependencies produce install instructions, for example:

```text
Reading Parquet files needs an engine such as pyarrow. Install with: pip install pyarrow
```

```text
ipywidgets is not available. Install it with: pip install ipywidgets,
or call load_data('path/to/file.csv') instead.
```

`uploader_status()` reports the environment and available mechanisms. The
widget remains the primary control; the desktop dialog is a guarded fallback and
is never required on a remote server.

---

## 6. Q1–Q10 regression report

The notebook was rebuilt and executed with
`python scripts/execute_stat8100_practical.py`.

| Check | Result |
| --- | --- |
| Code cells executed | 49 of 49, no error outputs |
| Progress sequence | `0, 1, 2, …, 10` (11 lines) |
| Verified result groups | 27 of 27 |
| Results marker | exactly one `MNH_VERIFIED_RESULTS_JSON:` |
| Fresh vs committed results | verified (float tolerance) |
| Q8 regression terms | `gest_age`, `bmi`, `anc_visits`, `iptp3` |
| Q9 | present and non-empty |
| Q10f | present and non-empty |
| `anc_cohort` preterm | analysed in Q1b, Q7c and Audit |
| Audit | present, all datasets audited |

Q1–Q10 behaviour and result keys are unchanged. The only diff in
`stat8100_practical_results.json` is last-bit floating-point drift from
re-execution (for example `0.6386730247741907` → `0.6386730247741905`), which
the execution verifier accepts within tolerance.

### Delivery smoke test

A dedicated smoke test re-reads the delivered notebook and artifacts:

```text
[PASS] notebook has 49 code cells
[PASS] notebook has 211 cells
[PASS] no code cell raised an error
[PASS] progress sequence is 0..10
[PASS] eleven progress lines
[PASS] single results marker
[PASS] all 27 expected result groups present
[PASS] result group count is 27
[PASS] Q8 regression uses anc_cohort gest_age
[PASS] anc_cohort preterm is still analysed
[PASS] Q9 survived
[PASS] Q10f survived
[PASS] setup registers the three datasets
[PASS] setup ships the adaptive uploader and direct loader
[PASS] setup ships isolation, schema and question-code helpers
[PASS] setup explains explicit dataset lookups
[PASS] companion documents the adaptive uploader
[PASS] companion documents direct path loading
[PASS] companion documents question-code normalisation
[PASS] site mirror matches stat8100_biostatistics_epidemiology_practical.ipynb
[PASS] site mirror matches stat8100_practical_companion.html
[PASS] site mirror matches stat8100_practical_results.json

SMOKE TEST PASSED: all checks green; 27 result groups; progress 0..10; no cell errors.
```

---

## 7. Tests

### Targeted suites

```text
python -m pytest tests/test_multi_csv_loader.py tests/test_stat8100_practical.py \
  tests/test_stat8100_setup_registry.py -q
# 42 passed
```

`tests/test_stat8100_setup_registry.py` is new and adds 12 focused tests:
dataset isolation, question-code normalisation, results/progress de-duplication,
`set_questions`, `require_columns`, multi-format `load_data` with partial
failure, metadata/summary/removal, uploader cancel/fallback/direct path,
in-memory uploads, missing Parquet engine guidance, missing ipywidgets guidance,
and strict JSON export.

### Full suite

```text
python -m pytest tests/ -q
# 14 failed, 344 passed, 2 skipped
```

All 14 failures are **pre-existing on clean upstream `8eaa500`** and are
unrelated to STAT 8100. They were reproduced in a separate worktree checked out
at `8eaa500` with no local changes:

- `tests/test_behaviour.py::test_service_worker_is_network_first_and_versions_match_everywhere`
- `tests/test_class_rep_ui.py::test_no_third_party_browser_storage_sources_are_loaded`
- `tests/test_code_editing.py::test_all_resource_pages_load_config_and_controller_once`
- `tests/test_code_editing.py::test_builders_emit_cloud_editor_config_and_controller`
- `tests/test_code_editing.py::test_service_workers_cache_controller_and_its_config`
- `tests/test_code_editing.py::test_build_identifiers_match_backend_frontend_and_static_site`
- `tests/test_crara_password_reset.py::test_crara_reset_ui_contract`
- `tests/test_install_top_bar.py::test_static_install_popup_is_not_suppressed_by_read_only_mode`
- `tests/test_statistics_lab.py::test_build_string_is_unchanged`
- `tests/test_structure.py::test_crara_preserves_latex_delimiters_through_markdown_and_bumps_assets`
- `tests/test_structure.py::test_statistical_tests_glossary_is_additive_and_reproducible`
- `tests/test_structure.py::test_springer_book_launcher_is_removed_and_crara_reference_remains`
- `tests/test_structure.py::test_generated_glossary_matches_generator_output`
- `tests/test_structure.py::test_setup_guide_is_a_direct_resources_subtab_behind_static_password_gate`

The 2 skips are the existing native-Chichewa review requirements.

### Updated test expectations

Two upstream assertions encoded constraints that the requested upgrade
deliberately changes:

- `tests/test_stat8100_practical.py` now scopes the "no `pip install`" rule to
  question cells. The setup intentionally names optional installs inside its
  reader guidance (`pip install pyarrow`, `pip install ipywidgets`), which is
  not an out-of-band requirement for any question.
- `tests/test_multi_csv_loader.py` now requires the browser widget plus the
  guarded headless-safe fallback, instead of forbidding every desktop dialog.
  The test still asserts the widget, `register_uploaded_files`, the
  "Initialise and upload datasets" heading, and the remote/headless guidance.

---

## 8. Environment limitations

- **Parquet:** `pyarrow` is not installed in this environment. The missing-engine
  path and its install guidance are tested; an end-to-end Parquet file was not
  read. `.xls` shares the Excel reader with `.xlsx`, which was exercised.
- **Desktop dialog:** tkinter is available on this Windows host, but remote or
  headless kernels cannot show a desktop dialog. The widget and direct-path
  loader remain available there.
- **Screenshot:** the in-app screenshot API requires a visible desktop window,
  which was not available during this run. The screenshot was therefore
  rendered with headless Chrome from the same `ipywidgets` widget code used by
  the setup cell (`stat8100_uploader_screenshot_v13.png` in the workspace
  root).
- **Unrelated failures:** the 14 pre-existing suite failures above are not
  addressed here and are unrelated to the STAT 8100 setup.
- **Floating point:** re-execution changes some regression values in the last
  binary digit; the verifier tolerance accepts them.
- Datasets are fixed-seed simulated teaching data. No clinical, causal or
  population claim is implied.

---

## 9. Files changed

- `scripts/stat8100_code_cells.py` — upgraded `CODE["setup"]`; audit cell
  tolerates arbitrary uploaded dataset names.
- `frontend/resources/stat8100_biostatistics_epidemiology_practical.ipynb` —
  rebuilt and executed.
- `frontend/resources/stat8100_practical_companion.html` — rebuilt.
- `frontend/resources/stat8100_practical_results.json` — re-verified.
- `site/resources/…` — the same three artifacts, byte-identical mirrors.
- `tests/test_stat8100_setup_registry.py` — new focused tests.
- `tests/test_stat8100_practical.py` — scoped install-guidance assertion.
- `tests/test_multi_csv_loader.py` — updated uploader expectation.

## 10. Reproduction

```powershell
cd MNH-Smart-Calendar-v13
python -m pytest tests/test_multi_csv_loader.py tests/test_stat8100_practical.py `
  tests/test_stat8100_setup_registry.py -q
python scripts/execute_stat8100_practical.py
python -m pytest tests/ -q
```

## 11. Screenshot

Screenshot captured from the real `ipywidgets.FileUpload` setup widget (headless
Chrome render of the same widget code): `stat8100_uploader_screenshot_v13.png`
(workspace root during this run).

The panel shows the real `ipywidgets.FileUpload` control (green "Choose
datasets" button), the multi-format instruction text, and the empty registry
state before any file is selected.
