import importlib

from fastapi.testclient import TestClient


PASSWORD = "resource-output-test-password"
PAGE = "stat8100-anc-manual"
URL = f"/api/resource-output/{PAGE}"


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("MNH_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("MNH_RESOURCE_EDIT_PASSWORD", PASSWORD)
    import app.config as config
    import app.database.connection as connection
    import app.api.routes as routes
    import app.main as main
    importlib.reload(config)
    importlib.reload(connection)
    importlib.reload(routes)
    importlib.reload(main)
    return TestClient(main.app)


def save(client, items, revision=0, password=PASSWORD, question="Q1"):
    return client.put(f"{URL}/{question}", json={
        "items": items,
        "revision": revision,
        "password": password,
        "editor_identity": "test-editor",
    })


def test_published_output_overrides_are_empty_until_an_editor_saves(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json()["outputs"] == {}


def test_password_protects_output_changes(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.post("/api/resource-code/authorize", json={"password": PASSWORD}).status_code == 200
    assert save(client, [{"kind": "text", "title": "Result", "text": "n = 400"}],
                password="wrong").status_code == 401
    assert save(client, [{"kind": "text", "title": "Result", "text": "n = 400"}]).status_code == 200


def test_output_is_shared_and_revisioned_between_clients(tmp_path, monkeypatch):
    first = make_client(tmp_path, monkeypatch)
    second = TestClient(first.app)
    items = [
        {"kind": "text", "title": "Summary table", "text": "n\tmean\n400\t3046.89", "execution_count": 12},
        {"kind": "image", "title": "JupyterLab figure", "data": "data:image/png;base64,aGVsbG8=", "execution_count": 12},
    ]
    saved = save(first, items)
    assert saved.status_code == 200
    assert saved.json()["revision"] == 1
    received = second.get(URL).json()["outputs"]["Q1"]
    assert received["items"] == items
    assert received["revision"] == 1


def test_stale_output_revision_is_rejected(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, [{"kind": "text", "text": "first"}]).status_code == 200
    assert save(client, [{"kind": "text", "text": "stale"}], revision=0).status_code == 409
    assert client.get(URL).json()["outputs"]["Q1"]["items"][0]["text"] == "first"


def test_empty_items_remove_published_output_and_keep_audit_history(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, [{"kind": "text", "text": "visible"}]).status_code == 200
    removed = save(client, [], revision=1)
    assert removed.status_code == 200
    assert removed.json()["action"] == "remove"
    assert client.get(URL).json()["outputs"]["Q1"]["items"] == []
    history = client.get(f"{URL}/Q1/history").json()["history"]
    assert [item["action"] for item in history] == ["save", "remove"]


def test_unknown_page_and_question_are_not_writable(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.put("/api/resource-output/other/Q1", json={
        "items": [], "revision": 0, "password": PASSWORD
    }).status_code == 404
    assert save(client, [], question="Q11").status_code == 404


def test_output_html_and_invalid_images_are_rejected(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, [{"kind": "html", "html": "<script>alert(1)</script>"}]).status_code == 422
    assert save(client, [{"kind": "image", "data": "data:image/svg+xml,<svg/>"}]).status_code == 422


def test_output_table_ddl_is_postgres_compatible():
    from app.database.postgres import adapt_sql
    ddl = """CREATE TABLE IF NOT EXISTS resource_output (
        page TEXT NOT NULL, question_id TEXT NOT NULL, items_json TEXT NOT NULL,
        revision INTEGER NOT NULL DEFAULT 1, updated_at BIGINT NOT NULL,
        editor_identity TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (page, question_id))"""
    assert adapt_sql(ddl) == ddl
