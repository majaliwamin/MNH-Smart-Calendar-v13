# Resources code editing

`code-edit.js` is one shared controller loaded by every Resources page that
shows Python or terminal code:

- `python-command-library.html`
- `python-statistical-tests-glossary.html`
- `chi-square-test-lab.html`
- `hypothesis-testing-lab.html`
- `python-jupyter-windows-setup-simulation.html`
- `stat8100_practical_companion.html`
- `stat-8100-biostatistics-python-workbook.html`
- `alternative-python-guide-must-teaching-slides.html`

Each matching code block starts read-only. Its compact icon toolbar provides
**Enable Editing**, **Save Changes**, **Copy Code**, **Download Code** and
**Restore Original**, plus a lock/pencil/check state badge. Buttons are
icon-only to save space; hovering, focusing or inspecting them exposes the
same action name through the accessible label and tooltip. Only the block
whose password prompt succeeded becomes editable.
Saved text is stored in `localStorage` under
`mnh.codeedit.v1:<page>:<example-id>`; the resource HTML is never changed.

## Security note

The editing password is `mnh`. This is deliberately a basic convenience gate:
the password is in client-side JavaScript and anyone who inspects the page can
find it. It is not authentication and must not be used to protect private data.
Real access control belongs on the server.

## Regenerating pages

`scripts/build_statistical_glossary.py` and
`scripts/build_stat8100_practical.py` must keep emitting the
`./js/code-edit.js?v=<build>` script tag, otherwise regenerated pages lose the
editor. `site/resources/js/code-edit.js` is a direct mirror for GitHub Pages.
