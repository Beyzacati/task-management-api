import pytest
from fastapi.testclient import TestClient

from database import get_db
from main import app


def database_must_not_be_used():
    yield None


@pytest.fixture
def client():
    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = database_must_not_be_used

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


def test_project_list_requires_login(client):
    response = client.get("/projects")

    assert response.status_code == 401


def test_my_profile_requires_login(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_register_rejects_invalid_data(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "gecersiz-adres",
            "password": "kisa",
        },
    )

    assert response.status_code == 422