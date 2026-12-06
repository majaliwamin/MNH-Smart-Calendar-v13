import importlib
from pathlib import Path

from fastapi.testclient import TestClient


PASSWORD = "resource-test-password"
PAGE = "python-command-library.html"
BLOCK = "block-1"
URL = f"/api/resource-code/{PAGE}/{BLOCK}"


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


def save(client, code, revision=0, password=PASSWORD, original="print('original')", action="save"):
    return client.put(URL, json={
        "code": code,
        "original_code": original,
        "revision": revision,
        "password": password,
        "action": action,
        "editor_identity": "test-editor",
    })


def test_correct_password_saves_shared_code_and_revision(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.post("/api/resource-code/authorize", json={"password": PASSWORD}).status_code == 200
    response = save(client, "print('shared')")
    assert response.status_code == 200
    assert response.json()["revision"] == 1
    assert client.get(URL).json()["current_code"] == "print('shared')"


def test_incorrect_password_is_rejected(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.post("/api/resource-code/authorize", json={"password": "wrong"}).status_code == 401
    assert save(client, "print('no')", password="wrong").status_code == 401


def test_independent_clients_read_same_cloud_version(tmp_path, monkeypatch):
    first = make_client(tmp_path, monkeypatch)
    second = TestClient(first.app)
    saved = save(first, "print('device A')")
    assert saved.status_code == 200
    received = second.get(URL)
    assert received.status_code == 200
    assert received.json()["current_code"] == "print('device A')"
    assert received.json()["revision"] == 1


def test_stale_revision_is_rejected_with_latest_revision(tmp_path, monkeypatch):
    client_a = make_client(tmp_path, monkeypatch)
    client_b = TestClient(client_a.app)
    assert save(client_a, "print('A')", revision=0).status_code == 200
    assert save(client_b, "print('B')", revision=0).status_code == 409
    assert client_b.get(URL).json()["current_code"] == "print('A')"


def test_saved_code_survives_new_test_client_and_database_reopen(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, "print('persistent')").status_code == 200
    client.close()
    # Reload the database and application modules against the same isolated path.
    second = make_client(tmp_path, monkeypatch)
    assert second.get(URL).json()["current_code"] == "print('persistent')"


def test_restore_original_creates_a_shared_revision(tmp_path, monkeypatch):
    client_a = make_client(tmp_path, monkeypatch)
    client_b = TestClient(client_a.app)
    assert save(client_a, "print('modified')").status_code == 200
    restored = save(client_a, "ignored", revision=1, original="changed page source", action="restore")
    assert restored.status_code == 200
    assert restored.json()["current_code"] == "print('original')"
    assert client_b.get(URL).json()["current_code"] == "print('original')"
    assert client_b.get(URL).json()["revision"] == 2


def test_page_sync_returns_all_saved_blocks(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, "print('one')").status_code == 200
    response = client.get(f"/api/resource-code/{PAGE}")
    assert response.status_code == 200
    assert response.json()["blocks"][BLOCK]["current_code"] == "print('one')"


def test_unknown_resource_page_is_not_writable(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    response = client.put("/api/resource-code/other.html/block-1", json={
        "code": "x", "original_code": "y", "revision": 0, "password": PASSWORD
    })
    assert response.status_code == 404


def test_postgres_sql_adapter_keeps_resource_table_ddl_compatible():
    from app.database.postgres import adapt_sql
    ddl = """CREATE TABLE IF NOT EXISTS resource_code (
        page TEXT NOT NULL, block_id TEXT NOT NULL, original_code TEXT NOT NULL,
        current_code TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
        updated_at BIGINT NOT NULL, editor_identity TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (page, block_id))"""
    assert adapt_sql(ddl) == ddl


def test_frontend_keeps_local_edits_as_migration_backup_not_authority():
    root = Path(__file__).resolve().parents[2]
    source = (root / "frontend/resources/js/code-edit.js").read_text(encoding="utf-8")
    assert "Review Local Edit" in source
    assert "mnh.codeedit.backup.v1" in source
    assert "fetchPageCloud" in source
    assert "unsaved draft is protected" in source
    assert 'var PASSWORD =' not in source

def test_each_cloud_revision_is_recoverable(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert save(client, "print('revision 1')", revision=0).status_code == 200
    assert save(client, "print('revision 2')", revision=1).status_code == 200
    history = client.get(f"{URL}/history")
    assert history.status_code == 200
    assert [item["revision"] for item in history.json()["history"]] == [1, 2]
    assert history.json()["history"][0]["code"] == "print('revision 1')"
