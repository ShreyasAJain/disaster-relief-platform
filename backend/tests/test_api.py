from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def test_full_relief_flow(client):
    assert client.get("/health").status_code == 200

    # Register coordinator
    coord = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ravi Coordinator",
            "email": "coord@relief.local",
            "password": "strongpassword",
            "role": "coordinator",
        },
    )
    assert coord.status_code == 201
    coord_headers = {"Authorization": f"Bearer {coord.json()['access_token']}"}

    # Coordinator adds resource
    res = client.post(
        "/api/v1/resources",
        headers=coord_headers,
        json={
            "item_name": "Clean Water Packs",
            "category": "Water",
            "quantity": 250,
            "location": "Ward 12 Shelter",
            "status": "available",
        },
    )
    assert res.status_code == 201

    # Register volunteer (cannot add resource, can report incident)
    vol = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Volunteer",
            "email": "asha@relief.local",
            "password": "strongpassword",
            "role": "volunteer",
        },
    )
    vol_headers = {"Authorization": f"Bearer {vol.json()['access_token']}"}
    forbidden = client.post(
        "/api/v1/resources",
        headers=vol_headers,
        json={"item_name": "Tents", "category": "Shelter", "quantity": 10, "location": "Zone B"},
    )
    assert forbidden.status_code == 403

    inc = client.post(
        "/api/v1/incidents",
        headers=vol_headers,
        json={
            "title": "Road Flooded Near Bridge",
            "location": "Sector 4",
            "severity": "critical",
            "description": "Access blocked for ambulance.",
        },
    )
    assert inc.status_code == 201
    assert len(client.get("/api/v1/incidents").json()) >= 1
    assert len(client.get("/api/v1/resources").json()) >= 1
