
import io

from openpyxl import load_workbook


VALID = {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "555-123-4567",
    "consent": True,
}


def make_event(client, headers, name="Spring Mixer"):
    res = client.post(
        "/events",
        json={"name": name, "location": "Dallas"},
        headers=headers
    )
    assert res.status_code == 200
    return res.json()["id"]


# ---------- Basics and login ----------

def test_home(client):
    res = client.get("/")
    assert res.status_code == 200


def test_login_success(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "testpass123"}
    )
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_login_wrong_password(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"}
    )
    assert res.status_code == 401


def test_protected_endpoints_need_login(client):
    for path in [
        "/events",
        "/export",
        "/admin/signups",
        "/admin/stats"
    ]:
        assert client.get(path).status_code == 401

    assert client.post(
        "/events",
        json={"name": "X"}
    ).status_code == 401


def test_fake_token_is_rejected(client):
    res = client.get(
        "/events",
        headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert res.status_code == 401


# ---------- Events ----------

def test_create_and_list_events(client, admin_headers):
    make_event(client, admin_headers, "Spring Mixer")

    res = client.get("/events", headers=admin_headers)

    assert res.status_code == 200
    assert [e["name"] for e in res.json()] == ["Spring Mixer"]


# ---------- Signup ----------

def test_signup_success(client, admin_headers):
    event_id = make_event(client, admin_headers)

    res = client.post(f"/signup/{event_id}", json=VALID)

    assert res.status_code == 200
    assert res.json()["message"] == "Registration successful!"
    assert res.json()["event_id"] == event_id


def test_signup_duplicate_returns_400(client, admin_headers):
    event_id = make_event(client, admin_headers)

    client.post(f"/signup/{event_id}", json=VALID)

    res = client.post(f"/signup/{event_id}", json=VALID)

    assert res.status_code == 400


def test_duplicate_email_is_case_insensitive(client, admin_headers):
    event_id = make_event(client, admin_headers)

    client.post(
        f"/signup/{event_id}",
        json={**VALID, "email": "Jane@Example.com"}
    )

    res = client.post(f"/signup/{event_id}", json=VALID)

    assert res.status_code == 400


def test_same_person_can_join_two_events(client, admin_headers):
    e1 = make_event(client, admin_headers, "Event One")
    e2 = make_event(client, admin_headers, "Event Two")

    assert client.post(
        f"/signup/{e1}", json=VALID
    ).status_code == 200

    assert client.post(
        f"/signup/{e2}", json=VALID
    ).status_code == 200

    stats = client.get(
        "/admin/stats",
        headers=admin_headers
    ).json()

    assert stats["total_people"] == 1
    assert stats["total_signups"] == 2


def test_signup_requires_consent(client, admin_headers):
    event_id = make_event(client, admin_headers)

    res = client.post(
        f"/signup/{event_id}",
        json={**VALID, "consent": False}
    )

    assert res.status_code == 422


def test_signup_rejects_bad_email(client, admin_headers):
    event_id = make_event(client, admin_headers)

    res = client.post(
        f"/signup/{event_id}",
        json={**VALID, "email": "not-an-email"}
    )

    assert res.status_code == 422


def test_signup_rejects_bad_phone(client, admin_headers):
    event_id = make_event(client, admin_headers)

    res = client.post(
        f"/signup/{event_id}",
        json={**VALID, "phone": "abc"}
    )

    assert res.status_code == 422


def test_signup_unknown_event_returns_404(client):
    res = client.post("/signup/999", json=VALID)

    assert res.status_code == 404


# ---------- QR code ----------

def test_qr_code_is_png(client, admin_headers):
    event_id = make_event(client, admin_headers)

    res = client.get(f"/events/{event_id}/qr")

    assert res.status_code == 200
    assert res.headers["content-type"] == "image/png"
    assert res.content.startswith(b"\x89PNG")


# ---------- Excel export ----------

def test_export_excel(client, admin_headers):
    event_id = make_event(client, admin_headers)

    client.post(f"/signup/{event_id}", json=VALID)

    res = client.get("/export", headers=admin_headers)

    assert res.status_code == 200
    assert "spreadsheetml" in res.headers["content-type"]

    ws = load_workbook(io.BytesIO(res.content)).active

    assert ws["A1"].value == "Name"
    assert ws["A2"].value == "Jane Doe"
    assert ws["B2"].value == "jane@example.com"


def test_export_blocks_formula_injection(client, admin_headers):
    event_id = make_event(client, admin_headers)

    client.post(
        f"/signup/{event_id}",
        json={**VALID, "name": "=1+1"}
    )

    res = client.get("/export", headers=admin_headers)

    ws = load_workbook(io.BytesIO(res.content)).active

    assert ws["A2"].value == "=1+1"
    assert ws["A2"].data_type == "s"


# ---------- Search ----------

def test_search_filters_results(client, admin_headers):
    event_id = make_event(client, admin_headers)

    client.post(f"/signup/{event_id}", json=VALID)

    client.post(
        f"/signup/{event_id}",
        json={
            **VALID,
            "name": "Bob Smith",
            "email": "bob@example.com"
        },
    )

    rows = client.get(
        "/admin/signups",
        params={"q": "jane"},
        headers=admin_headers
    ).json()

    assert len(rows) == 1
    assert rows[0]["name"] == "Jane Doe"

    rows = client.get(
        "/admin/signups",
        params={"q": "nobody"},
        headers=admin_headers
    ).json()

    assert rows == []


# ---------- Rate limiting ----------

def test_login_is_rate_limited(client):
    for _ in range(5):
        client.post(
            "/login",
            data={"username": "admin", "password": "wrong"}
        )

    res = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"}
    )

    assert res.status_code == 429
