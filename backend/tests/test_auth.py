def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice",
            "full_name": "Alice Dev",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert data["user"]["email"] == "alice@example.com"

    # Duplicate rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice2",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Valid login
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Protected /me works
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "alice"

    # Wrong password rejected
    bad = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401


def test_protected_endpoint_requires_token(client):
    res = client.get("/api/repositories")
    assert res.status_code == 401
