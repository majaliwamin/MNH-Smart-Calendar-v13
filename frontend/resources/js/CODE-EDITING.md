# Shared Resources code editing

The Resources editor is backed by the MNH Calendar API and its configured
SQLite or PostgreSQL/Neon database. Cloud records are the source of truth;
browser storage is never treated as the published version.

## Supported resource pages

- `python-command-library.html`
- `python-statistical-tests-glossary.html`
- `chi-square-test-lab.html`
- `hypothesis-testing-lab.html`
- `python-jupyter-windows-setup-simulation.html`
- `stat8100_practical_companion.html`
- `stat-8100-biostatistics-python-workbook.html`
- `alternative-python-guide-must-teaching-slides.html`

The toolbar retains **Enable Editing**, **Save Changes**, **Copy Code**,
**Download Code**, and **Restore Original**. A save is confirmed only after
the API commits it. Pages fetch all block revisions in one request and poll
approximately every 20 seconds, plus on tab focus/visibility changes.

## Deployment configuration (required)

1. In the Render dashboard, open the existing `mnh-calendar` web service.
2. Under **Environment**, add `MNH_RESOURCE_EDIT_PASSWORD` as a secret
   environment variable. Set its value to the administrator-approved editing
   password. Do not commit the value to Git. The Render blueprint declares
   this variable with `sync: false`.
3. Set `window.MNH_API_BASE_URL` in
   `resources/js/code-edit-config.js` to the exact HTTPS origin of the
   deployed MNH Calendar API (origin only; no trailing slash and no `/api`
   suffix). The same file is mirrored under `frontend/resources/js` and
   `site/resources/js`. Do not guess the Render hostname; use the actual
   service URL shown in Render.
4. Confirm the API CORS allowlist includes the exact GitHub Pages origin.
   `https://majaliwamin.github.io` is already included in the application
   configuration. If the site uses another custom origin, add it to
   `MNH_CORS_ORIGINS` in Render.
5. Deploy the API and static Resources files. Verify
   `/api/health/ready`, then test authorize, save, page retrieval, and restore
   using two separate browsers/devices.

Local development defaults to the existing local API origin and SQLite.
When `DATABASE_URL` is set, the existing database abstraction uses
PostgreSQL/Neon. The optional `MNH_CLOUD_MIRROR_URL` remains the existing
local-to-cloud mirror mechanism.

## API

- `POST /api/resource-code/authorize` checks the password server-side.
- `GET /api/resource-code/{page}` retrieves all saved blocks for a page.
- `GET /api/resource-code/{page}/{block_id}` retrieves one block.
- `GET /api/resource-code/{page}/{block_id}/history` returns its revision
  history.
- `PUT /api/resource-code/{page}/{block_id}` saves or restores a block.

Each block has a canonical original, current code, monotonically increasing
revision, update timestamp, and optional editor label. Every published
revision is retained in `resource_code_revisions`. Writes require the
server-side password and expected revision; stale writes return HTTP 409.
The server compares passwords in constant time. The password is never
embedded in the browser JavaScript; it is held in memory after server
authorization and submitted over HTTPS with each write.

## Legacy browser edits and conflicts

Existing `mnh.codeedit.v1:<page>:<example-id>` values are not automatically
applied over cloud content. The toolbar exposes **Review Local Edit** when a
legacy value exists. Publishing requires explicit confirmation and server
authorization. A browser backup is retained under
`mnh.codeedit.backup.v1:<page>:<example-id>`.

Unsaved edits are not replaced by polling. If a stale revision is submitted,
the API returns 409; the latest cloud version is fetched and the user can
choose **Review Cloud Version**. The existing draft is backed up before a
user explicitly replaces it with the cloud copy.

**Security limitation:** the shared password is a basic editor gate, not
individual user identity or role-based authorization. Use a strong,
administrator-controlled secret and HTTPS. The optional editor label is
user-supplied metadata, not proof of identity.
