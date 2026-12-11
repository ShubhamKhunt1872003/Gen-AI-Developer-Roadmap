import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def temp_store(tmp_path, monkeypatch):
    """Point the app at a throwaway JSON file so tests never touch real data.

    load_applications/save_applications read main.FILE at call time, so
    patching the attribute on the module is enough.
    """
    monkeypatch.setattr(main, "FILE", str(tmp_path / "applications.json"))


@pytest.fixture
def application_data():
    return {
        "company": "Test Company",
        "role": "Test Role",
        "status": "applied",
    }


def test_create_application(application_data):
    response = client.post("/applications", json=application_data)
    assert response.status_code == 201
    data = response.json()
    assert data["company"] == application_data["company"]
    assert data["role"] == application_data["role"]
    assert data["status"] == application_data["status"]


def test_get_applications():
    response = client.get("/applications?status=applied")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_application_by_id(application_data):
    # First, create a new application to ensure there is at least one application
    create_response = client.post("/applications", json=application_data)
    assert create_response.status_code == 201
    created_application = create_response.json()
    application_id = created_application["id"]

    # Now, retrieve the application by ID
    response = client.get(f"/applications/{application_id}")
    assert response.status_code == 200
    assert response.json() == created_application


def test_get_application_by_id_not_found():
    response = client.get("/applications/99999")
    assert response.status_code == 404


def test_create_application_invalid_body():
    invalid_data = {
        "company": "Invalid Company",
        "role": "Invalid Role",
        # Missing 'status' field
    }
    response = client.post("/applications", json=invalid_data)
    assert response.status_code == 422  # Unprocessable Entity
