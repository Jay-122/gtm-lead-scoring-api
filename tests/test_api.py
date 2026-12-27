"""API tests - har test ke upar comment hai ki wo kya check karta hai."""

from tests.conftest import HIGH_LEAD, LOW_LEAD


# Health endpoint: server + database dono zinda hain?
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database"] == "ok"
    assert "X-Request-ID" in response.headers


# Perfect ICP lead: score 100, route sales, email lowercase ho gaya?
def test_create_high_lead_scores_100_sales(client):
    response = client.post("/webhooks/lead", json=HIGH_LEAD)
    assert response.status_code == 201
    body = response.json()
    assert body["score"] == 100
    assert body["route"] == "sales"
    assert body["email"] == "priya.sharma@example.com"
    assert body["duplicate"] is False
    assert body["breakdown"] == {
        "title": 30, "company_size": 30, "industry": 25, "hiring_signal": 15
    }
    assert len(body["reasons"]) == 4


# Weak lead: score 20, route nurture.
def test_create_low_lead_goes_to_nurture(client):
    response = client.post("/webhooks/lead", json=LOW_LEAD)
    assert response.status_code == 201
    body = response.json()
    assert body["score"] == 20
    assert body["route"] == "nurture"


# Same email dobara: naya row nahi, duplicate=true, status 200, same id.
def test_duplicate_email_returns_existing(client):
    first = client.post("/webhooks/lead", json=HIGH_LEAD).json()
    second_response = client.post("/webhooks/lead", json=HIGH_LEAD)
    assert second_response.status_code == 200
    second = second_response.json()
    assert second["duplicate"] is True
    assert second["id"] == first["id"]


# Idempotency-Key replay: same key = same lead, chahe email alag ho.
def test_idempotency_key_replay(client):
    headers = {"Idempotency-Key": "webhook-123"}
    first = client.post("/webhooks/lead", json=HIGH_LEAD, headers=headers)
    assert first.status_code == 201
    replay = client.post(
        "/webhooks/lead",
        json={**LOW_LEAD, "email": "other@example.com"},
        headers=headers,
    )
    assert replay.status_code == 200
    assert replay.json()["id"] == first.json()["id"]
    assert replay.json()["duplicate"] is True


# Galat email / khaali name: Pydantic 422 dega.
def test_validation_error_422(client):
    bad_email = client.post("/webhooks/lead", json={**HIGH_LEAD, "email": "not-an-email"})
    assert bad_email.status_code == 422
    empty_name = client.post("/webhooks/lead", json={**HIGH_LEAD, "name": ""})
    assert empty_name.status_code == 422


# API_KEY set hai to bina key ke 401, sahi key ke saath 201.
def test_auth_enforced_when_key_set(auth_client):
    no_key = auth_client.post("/webhooks/lead", json=HIGH_LEAD)
    assert no_key.status_code == 401
    wrong_key = auth_client.post(
        "/webhooks/lead", json=HIGH_LEAD, headers={"X-API-Key": "wrong"}
    )
    assert wrong_key.status_code == 401
    ok = auth_client.post(
        "/webhooks/lead", json=HIGH_LEAD, headers={"X-API-Key": "test-secret-key"}
    )
    assert ok.status_code == 201
    # Health hamesha public hai (load balancer / Docker healthcheck ke liye).
    assert auth_client.get("/health").status_code == 200


# Pagination + filters: route aur min_score kaam karte hain?
def test_list_pagination_and_filters(client):
    client.post("/webhooks/lead", json=HIGH_LEAD)
    client.post("/webhooks/lead", json=LOW_LEAD)
    client.post(
        "/webhooks/lead",
        json={**LOW_LEAD, "name": "Sana", "email": "sana@example.com"},
    )

    all_leads = client.get("/leads").json()
    assert len(all_leads) == 3
    assert all_leads[0]["score"] == 100  # highest score first

    page = client.get("/leads", params={"limit": 2, "offset": 2}).json()
    assert len(page) == 1

    sales_only = client.get("/leads", params={"route": "sales"}).json()
    assert len(sales_only) == 1
    assert sales_only[0]["route"] == "sales"

    strong = client.get("/leads", params={"min_score": 70}).json()
    assert len(strong) == 1


# Stats: total, sales, nurture, average sahi hai?
def test_stats(client):
    client.post("/webhooks/lead", json=HIGH_LEAD)
    client.post("/webhooks/lead", json=LOW_LEAD)
    body = client.get("/stats").json()
    assert body == {
        "total": 2, "sales": 1, "nurture": 1,
        "average_score": 60.0, "duplicates_blocked": 0,
    }


# Jo lead hai hi nahi: 404.
def test_get_missing_lead_404(client):
    assert client.get("/leads/9999").status_code == 404


# Status lifecycle: new -> contacted, galat status pe 422.
def test_status_update(client):
    lead = client.post("/webhooks/lead", json=HIGH_LEAD).json()
    assert lead["status"] == "new"
    updated = client.patch(f"/leads/{lead['id']}/status", json={"status": "contacted"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"
    bad = client.patch(f"/leads/{lead['id']}/status", json={"status": "banana"})
    assert bad.status_code == 422


# Soft delete: delete ke baad lead dikhna band, stats se bhi gaya.
def test_soft_delete(client):
    lead = client.post("/webhooks/lead", json=HIGH_LEAD).json()
    assert client.delete(f"/leads/{lead['id']}").status_code == 204
    assert client.get(f"/leads/{lead['id']}").status_code == 404
    assert client.get("/stats").json()["total"] == 0


# CSV export: header + lead ki row aati hai?
def test_csv_export(client):
    client.post("/webhooks/lead", json=HIGH_LEAD)
    response = client.get("/leads/export.csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("id,name,email")
    assert "priya.sharma@example.com" in lines[1]
