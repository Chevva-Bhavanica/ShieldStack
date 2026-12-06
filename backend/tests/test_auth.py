"""Authentication endpoint tests (/api/auth/*)."""

from fastapi.testclient import TestClient


def test_register_login_and_me_flow(client: TestClient) -> None:
    """User should be able to register, log in, and query /api/auth/me."""
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alex Rivera",
            "email": "alex@shieldstack.dev",
            "password": "StrongPassword123!",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["access_token"]
    assert reg_data["user"]["email"] == "alex@shieldstack.dev"

    # Duplicate email rejected
    dup_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alex Duplicate",
            "email": "ALEX@shieldstack.dev",
            "password": "StrongPassword123!",
        },
    )
    assert dup_res.status_code == 409

    # Login succeeds
    login_res = client.post(
        "/api/auth/login",
        json={"email": "alex@shieldstack.dev", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Protected /me endpoint works with token and fails without token
    assert client.get("/api/auth/me").status_code == 401
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Alex Rivera"

    # Wrong password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alex@shieldstack.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
