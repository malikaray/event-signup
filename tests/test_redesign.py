
def create_event(client, headers):
    response = client.post(
        "/events",
        json={"name": "Demo Workshop", "location": "Dallas"},
        headers=headers
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_homepage_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "EventFlow" in response.text
    assert "/demo" in response.text


def test_public_demo_page(client):
    response = client.get("/demo")
    assert response.status_code == 200
    assert "Sign in as Demo Admin" in response.text


def test_demo_qr_code(client):
    response = client.get("/demo/qr/1")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_public_event_details(client, admin_headers):
    event_id = create_event(client, admin_headers)

    response = client.get(f"/events/{event_id}/details")

    assert response.status_code == 200
    assert response.json()["name"] == "Demo Workshop"
    assert response.json()["location"] == "Dallas"


def test_event_management_requires_login(client):
    assert client.put(
        "/events/1",
        json={"name": "Updated Event"}
    ).status_code == 401

    assert client.delete("/events/1").status_code == 401


def test_edit_event(client, admin_headers):
    event_id = create_event(client, admin_headers)

    response = client.put(
        f"/events/{event_id}",
        json={
            "name": "Updated Workshop",
            "location": "Frisco"
        },
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Workshop"
    assert response.json()["id"] == event_id


def test_delete_empty_event(client, admin_headers):
    event_id = create_event(client, admin_headers)

    response = client.delete(
        f"/events/{event_id}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert client.get(
        f"/events/{event_id}/details"
    ).status_code == 404


def test_cannot_delete_event_with_registrations(
    client, admin_headers
):
    event_id = create_event(client, admin_headers)

    response = client.post(
        f"/signup/{event_id}",
        json={
            "name": "Demo Attendee",
            "email": "demo@example.com",
            "phone": "2145550101",
            "consent": True
        }
    )

    assert response.status_code == 200

    response = client.delete(
        f"/events/{event_id}",
        headers=admin_headers
    )

    assert response.status_code == 409
