from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from database import get_db
from main import app


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestSettings(BaseSettings):
    test_database_url: str

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env.test",
        env_file_encoding="utf-8",
    )


@pytest.fixture
def db_client():
    settings = TestSettings()
    url = make_url(settings.test_database_url)

    # Yanlışlıkla geliştirme veritabanında test çalıştırmayı engeller.
    if url.database != "task_manager_test":
        raise RuntimeError(
            "Test bağlantısı task_manager_test veritabanını kullanmalı."
        )

    engine = create_engine(url)

    try:
        with engine.connect() as connection:
            transaction = connection.begin()

            def override_get_db():
                with Session(
                    bind=connection,
                    join_transaction_mode="create_savepoint",
                    expire_on_commit=False,
                ) as session:
                    yield session

            previous_overrides = app.dependency_overrides.copy()
            app.dependency_overrides[get_db] = override_get_db

            try:
                with TestClient(app) as client:
                    yield client
            finally:
                app.dependency_overrides.clear()
                app.dependency_overrides.update(previous_overrides)

                if transaction.is_active:
                    transaction.rollback()
    finally:
        engine.dispose()


def register_and_login(client):
    credentials = {
        "email": f"test-{uuid4().hex}@example.com",
        "password": "TestParolasi2026!",
    }

    register_response = client.post(
        "/auth/register",
        json=credentials,
    )

    assert register_response.status_code == 201
    assert "password" not in register_response.json()
    assert "password_hash" not in register_response.json()

    login_response = client.post(
        "/auth/login",
        json=credentials,
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}",
    }

    return register_response.json(), headers

def test_register_login_and_profile(db_client):
    user, headers = register_and_login(db_client)

    response = db_client.get(
        "/users/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == user["id"]
    assert response.json()["email"] == user["email"]

def test_other_user_cannot_access_project(db_client):
    owner, owner_headers = register_and_login(db_client)
    _, other_headers = register_and_login(db_client)

    create_response = db_client.post(
        "/projects",
        headers=owner_headers,
        json={
            "name": "Özel proje",
            "description": "Sahiplik testi",
        },
    )

    assert create_response.status_code == 201

    project = create_response.json()
    project_id = project["id"]

    assert project["owner_id"] == owner["id"]

    # Başka kullanıcı projeyi okuyamaz.
    response = db_client.get(
        f"/projects/{project_id}",
        headers=other_headers,
    )
    assert response.status_code == 404

    # Başka kullanıcı projeyi değiştiremez.
    response = db_client.patch(
        f"/projects/{project_id}",
        headers=other_headers,
        json={"name": "İzinsiz değişiklik"},
    )
    assert response.status_code == 404

    # Başka kullanıcı projeyi silemez.
    response = db_client.delete(
        f"/projects/{project_id}",
        headers=other_headers,
    )
    assert response.status_code == 404

    # Proje sahibinde kayıt korunmuş olmalı.
    response = db_client.get(
        f"/projects/{project_id}",
        headers=owner_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Özel proje"

def test_other_user_cannot_access_tasks(db_client):
    _, owner_headers = register_and_login(db_client)
    _, other_headers = register_and_login(db_client)

    project_response = db_client.post(
        "/projects",
        headers=owner_headers,
        json={"name": "Görev sahipliği testi"},
    )
    assert project_response.status_code == 201

    project_id = project_response.json()["id"]

    task_response = db_client.post(
        f"/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "Korunan görev"},
    )
    assert task_response.status_code == 201

    task_id = task_response.json()["id"]

    # Başka kullanıcı projeye görev ekleyemez.
    response = db_client.post(
        f"/projects/{project_id}/tasks",
        headers=other_headers,
        json={"title": "İzinsiz görev"},
    )
    assert response.status_code == 404

    # Başka kullanıcı görevleri listeleyemez.
    response = db_client.get(
        f"/projects/{project_id}/tasks",
        headers=other_headers,
    )
    assert response.status_code == 404

    # Başka kullanıcı görevi güncelleyemez.
    response = db_client.patch(
        f"/tasks/{task_id}",
        headers=other_headers,
        json={"status": "done"},
    )
    assert response.status_code == 404

    # Başka kullanıcı görevi silemez.
    response = db_client.delete(
        f"/tasks/{task_id}",
        headers=other_headers,
    )
    assert response.status_code == 404

    # Sahibinin listesinde yalnızca ilk görev kalmalı.
    response = db_client.get(
        f"/projects/{project_id}/tasks",
        headers=owner_headers,
    )
    assert response.status_code == 200

    tasks = response.json()

    assert len(tasks) == 1
    assert tasks[0]["id"] == task_id
    assert tasks[0]["status"] == "todo"

def test_task_filter_and_pagination(db_client):
    _, headers = register_and_login(db_client)

    project_response = db_client.post(
        "/projects",
        headers=headers,
        json={"name": "Listeleme testi"},
    )
    assert project_response.status_code == 201

    project_id = project_response.json()["id"]

    done_task_ids = []

    for title, task_status in [
        ("Birinci görev", "done"),
        ("İkinci görev", "todo"),
        ("Üçüncü görev", "done"),
    ]:
        response = db_client.post(
            f"/projects/{project_id}/tasks",
            headers=headers,
            json={
                "title": title,
                "status": task_status,
            },
        )
        assert response.status_code == 201

        if task_status == "done":
            done_task_ids.append(response.json()["id"])

    # Filtrelenmiş listenin ilk kaydı.
    response = db_client.get(
        f"/projects/{project_id}/tasks",
        headers=headers,
        params={
            "status": "done",
            "limit": 1,
            "offset": 0,
        },
    )
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [
        done_task_ids[0]
    ]

    # Filtrelenmiş listenin ikinci kaydı.
    response = db_client.get(
        f"/projects/{project_id}/tasks",
        headers=headers,
        params={
            "status": "done",
            "limit": 1,
            "offset": 1,
        },
    )
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [
        done_task_ids[1]
    ]

    # Geçersiz sayfalama değerleri reddedilmeli.
    for params in [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ]:
        response = db_client.get(
            f"/projects/{project_id}/tasks",
            headers=headers,
            params=params,
        )
        assert response.status_code == 422