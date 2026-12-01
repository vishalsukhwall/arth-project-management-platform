import jwt
from app.core.config import settings


def test_register_success(client):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Jane Doe",
            "email": "Jane.Doe@Example.com",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["email"] == "jane.doe@example.com"
    assert body["data"]["name"] == "Jane Doe"
    assert "password_hash" not in body["data"]


def test_register_duplicate_email_fails(client, user_alice):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Another Alice",
            "email": user_alice["user"]["email"],
            "password": "Password123",
        },
    )
    assert res.status_code == 409
    assert res.json()["success"] is False


def test_register_weak_password_fails(client):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Weak User",
            "email": "weak@example.com",
            "password": "password",  # missing uppercase and digit
        },
    )
    assert res.status_code == 422
    assert res.json()["success"] is False


def test_login_returns_valid_jwt_claims_and_user(client, user_alice):
    res = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass123"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    token = body["data"]["access_token"]
    decoded = jwt.decode(
        token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
    )
    assert decoded["sub"] == str(user_alice["user"]["id"])
    assert "exp" in decoded
    assert "iat" in decoded
    assert body["data"]["user"]["email"] == "alice@example.com"


def test_login_invalid_credentials_fails(client, user_alice):
    res = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword1"},
    )
    assert res.status_code == 401
    assert res.json()["success"] is False


def test_get_me_requires_authentication(client, user_alice):
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    invalid = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert invalid.status_code == 401

    auth = client.get("/api/auth/me", headers=user_alice["headers"])
    assert auth.status_code == 200
    assert auth.json()["data"]["email"] == "alice@example.com"


def test_logout_revokes_token(client, user_alice):
    logout_res = client.post("/api/auth/logout", headers=user_alice["headers"])
    assert logout_res.status_code == 200
    assert logout_res.json()["success"] is True

    me_after_logout = client.get("/api/auth/me", headers=user_alice["headers"])
    assert me_after_logout.status_code == 401
