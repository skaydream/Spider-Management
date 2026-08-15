import pytest

from apps.accounts.models import User


@pytest.mark.django_db
def test_login_and_me(client):
    User.objects.create_user(email="owner@example.com", password="strong-pass-123")
    login = client.post(
        "/api/v1/auth/login",
        {"email": "owner@example.com", "password": "strong-pass-123"},
        content_type="application/json",
    )
    assert login.status_code == 200
    assert "password" not in login.json()

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.com"


@pytest.mark.django_db
def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 403


@pytest.mark.django_db
def test_invalid_credentials_use_error_envelope(client):
    response = client.post(
        "/api/v1/auth/login",
        {"email": "missing@example.com", "password": "wrong"},
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_credentials"
    assert response.json()["request_id"]


def test_csrf_endpoint_sets_cookie(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    assert "csrftoken" in response.cookies
