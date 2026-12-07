import pytest
from app import create_app

@pytest.fixture()
def client(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": str(tmp_path / "test.db")})
    return app.test_client()

def csrf(client):
    with client.session_transaction() as s:
        return s.get("_csrf")

def add_item(client, tag="LAP-001"):
    client.get("/")
    return client.post("/equipment/new", data={"_csrf_token":csrf(client), "asset_tag":tag,
        "name":"Laptop", "category":"Computer", "condition":"Good", "notes":""}, follow_redirects=True)

def test_dashboard(client):
    assert client.get("/").status_code == 200

def test_add_and_api(client):
    response = add_item(client)
    assert response.status_code == 200
    assert b"Laptop" in response.data
    assert client.get("/api/equipment").json[0]["asset_tag"] == "LAP-001"

def test_duplicate_asset_tag_rejected(client):
    add_item(client)
    response = add_item(client)
    assert b"already exists" in response.data

def test_checkout_and_return(client):
    add_item(client)
    item_id = client.get("/api/equipment").json[0]["id"]
    client.get(f"/checkout/{item_id}")
    response = client.post(f"/checkout/{item_id}", data={"_csrf_token":csrf(client),
        "borrower_name":"Casey Student", "borrower_email":"casey@example.edu",
        "checkout_date":"2026-12-07", "due_date":"2026-12-14"}, follow_redirects=True)
    assert b"Checkout recorded" in response.data
    data = client.get("/api/equipment").json[0]
    assert data["status"] == "checked_out"
    history = client.get("/history").data
    assert b"Casey Student" in history
    with client.application.app_context():
        pass
    # The return form posts to the active checkout record; get its ID from history via a direct DB read.
    import sqlite3
    conn = sqlite3.connect(client.application.config["DATABASE"])
    checkout_id = conn.execute("SELECT id FROM checkouts").fetchone()[0]
    conn.close()
    client.post(f"/return/{checkout_id}", data={"_csrf_token":csrf(client)}, follow_redirects=True)
    assert client.get("/api/equipment").json[0]["status"] == "available"

def test_invalid_post_without_csrf(client):
    assert client.post("/equipment/new", data={"asset_tag":"X"}).status_code == 400

def test_csv_export(client):
    add_item(client)
    response = client.get("/export.csv")
    assert response.status_code == 200
    assert b"Asset tag" in response.data
