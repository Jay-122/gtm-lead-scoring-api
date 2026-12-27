"""SignalRoute design ke backend gaps ke tests: source, duplicates_blocked, won."""

from app.config import Settings, normalize_database_url
from tests.conftest import HIGH_LEAD, LOW_LEAD


# Source save hota hai, lowercase hota hai, response me aata hai.
def test_source_saved_and_normalized(client):
    response = client.post(
        "/webhooks/lead", json={**HIGH_LEAD, "source": " Clay "}
    )
    assert response.status_code == 201
    assert response.json()["source"] == "clay"


# Source nahi bheja to default "unknown".
def test_source_defaults_to_unknown(client):
    response = client.post("/webhooks/lead", json=HIGH_LEAD)
    assert response.json()["source"] == "unknown"


# /leads?source=clay sirf wahi lead deta hai.
def test_list_filter_by_source(client):
    client.post("/webhooks/lead", json={**HIGH_LEAD, "source": "clay"})
    client.post("/webhooks/lead", json={**LOW_LEAD, "source": "website"})
    clay = client.get("/leads", params={"source": "clay"}).json()
    assert len(clay) == 1
    assert clay[0]["source"] == "clay"
    website = client.get("/leads", params={"source": "WEBSITE"}).json()
    assert len(website) == 1


# duplicates_blocked real count hai: email dup + idempotency replay = 2.
def test_duplicates_blocked_counts_real_events(client):
    headers = {"Idempotency-Key": "dup-test-1"}
    client.post("/webhooks/lead", json=HIGH_LEAD, headers=headers)
    client.post("/webhooks/lead", json=HIGH_LEAD)  # email duplicate
    client.post("/webhooks/lead", json=LOW_LEAD, headers=headers)  # replay
    stats = client.get("/stats").json()
    assert stats["total"] == 1
    assert stats["duplicates_blocked"] == 2


# Koi duplicate nahi to count 0.
def test_duplicates_blocked_zero_when_none(client):
    client.post("/webhooks/lead", json=HIGH_LEAD)
    assert client.get("/stats").json()["duplicates_blocked"] == 0


# Kanban ka "won" status ab valid hai.
def test_status_won(client):
    lead = client.post("/webhooks/lead", json=HIGH_LEAD).json()
    response = client.patch(
        f"/leads/{lead['id']}/status", json={"status": "won"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "won"


# Neon/Render wala postgres:// URL SQLAlchemy ke liye normalize hota hai.
def test_postgres_url_normalized():
    assert normalize_database_url("postgres://u:p@host/db") == (
        "postgresql+psycopg2://u:p@host/db"
    )
    assert normalize_database_url("postgresql://u:p@host/db") == (
        "postgresql+psycopg2://u:p@host/db"
    )
    assert normalize_database_url("sqlite:///./leads.db") == "sqlite:///./leads.db"
    settings = Settings(database_url="postgres://u:p@host/db")
    assert settings.database_url == "postgresql+psycopg2://u:p@host/db"
