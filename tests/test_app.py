import copy
import pytest
from fastapi.testclient import TestClient

from src import app as app_module

client = TestClient(app_module.app)


@pytest.fixture(autouse=True)
def restore_activities():
    """Restore the in-memory activities dict before each test for isolation."""
    original = copy.deepcopy(app_module.activities)
    yield
    app_module.activities.clear()
    app_module.activities.update(original)


def test_get_activities_returns_dict():
    # Arrange
    # Act
    resp = client.get("/activities")
    # Assert
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, dict)
    assert "Chess Club" in data


def test_signup_success_and_duplicate_fails():
    # Arrange
    activity = "Chess Club"
    email = "newstudent@example.com"
    # Ensure clean state
    if email in app_module.activities[activity]["participants"]:
        app_module.activities[activity]["participants"].remove(email)

    # Act - signup
    resp = client.post(f"/activities/{activity}/signup", params={"email": email})

    # Assert
    assert resp.status_code == 200
    # Verify via API GET that participant is present
    resp_get = client.get("/activities")
    assert email in resp_get.json()[activity]["participants"]

    # Act - duplicate signup
    dup = client.post(f"/activities/{activity}/signup", params={"email": email})
    # Assert duplicate is rejected
    assert dup.status_code == 400


def test_unregister_success_and_missing_returns_404():
    # Arrange
    activity = "Chess Club"
    email = "tempremove@example.com"
    # Ensure participant present via API
    client.delete(f"/activities/{activity}/participants", params={"email": email})
    client.post(f"/activities/{activity}/signup", params={"email": email})

    # Act - unregister
    resp = client.delete(f"/activities/{activity}/participants", params={"email": email})

    # Assert
    assert resp.status_code == 200
    resp_get = client.get("/activities")
    assert email not in resp_get.json()[activity]["participants"]

    # Act - unregister missing
    resp2 = client.delete(f"/activities/{activity}/participants", params={"email": "noone@example.com"})
    assert resp2.status_code == 404
import sys
from pathlib import Path

# Ensure src is importable
sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_get_activities():
    r = client.get("/activities")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, dict)
    assert "Chess Club" in data


def test_signup_and_unregister():
    activity = "Chess Club"
    email = "test@example.com"

    # Remove if already present from earlier runs
    r = client.get("/activities")
    participants = r.json()[activity]["participants"]
    if email in participants:
        client.delete(f"/activities/{activity}/participants", params={"email": email})

    # Sign up
    r = client.post(f"/activities/{activity}/signup", params={"email": email})
    assert r.status_code == 200
    assert email in client.get("/activities").json()[activity]["participants"]

    # Unregister
    r = client.delete(f"/activities/{activity}/participants", params={"email": email})
    assert r.status_code == 200
    assert email not in client.get("/activities").json()[activity]["participants"]
