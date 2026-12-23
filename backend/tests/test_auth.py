import pytest

pytestmark = pytest.mark.asyncio


async def test_register_then_me(client):
    r = await client.post("/api/auth/register", json={"username": "alice", "password": "secret1"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert r.json()["username"] == "alice"
    r2 = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 200 and r2.json()["username"] == "alice"


async def test_duplicate_username_conflicts(client):
    await client.post("/api/auth/register", json={"username": "bob", "password": "secret1"})
    r = await client.post("/api/auth/register", json={"username": "bob", "password": "secret2"})
    assert r.status_code == 409


async def test_short_password_rejected(client):
    r = await client.post("/api/auth/register", json={"username": "carol", "password": "12345"})
    assert r.status_code == 400


async def test_login_wrong_password(client):
    await client.post("/api/auth/register", json={"username": "dave", "password": "secret1"})
    r = await client.post("/api/auth/login", json={"username": "dave", "password": "nope123"})
    assert r.status_code == 401


async def test_me_requires_token(client):
    assert (await client.get("/api/auth/me")).status_code == 401
