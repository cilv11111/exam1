import pytest

pytestmark = pytest.mark.asyncio


async def test_create_list_rename_delete(client, auth):
    h = await auth("alice")
    r = await client.post("/api/conversations", headers=h)
    cid = r.json()["id"]
    assert r.json()["title"] == "新对话"

    names = [c["title"] for c in (await client.get("/api/conversations", headers=h)).json()]
    assert "新对话" in names

    r = await client.patch(f"/api/conversations/{cid}", json={"title": "  旅行计划  "}, headers=h)
    assert r.json()["title"] == "旅行计划"

    assert (await client.delete(f"/api/conversations/{cid}", headers=h)).status_code == 204


async def test_blank_or_long_title_rejected(client, auth):
    h = await auth("bob")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    r = await client.patch(f"/api/conversations/{cid}", json={"title": "   "}, headers=h)
    assert r.status_code == 400
    r = await client.patch(f"/api/conversations/{cid}", json={"title": "x" * 101}, headers=h)
    assert r.status_code == 400


async def test_cross_user_access_is_404(client, auth):
    a = await auth("alice")
    b = await auth("bob")
    cid = (await client.post("/api/conversations", headers=a)).json()["id"]
    assert (await client.get(f"/api/conversations/{cid}/messages", headers=b)).status_code == 404
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "抢"}, headers=b)).status_code == 404
    assert (await client.delete(f"/api/conversations/{cid}", headers=b)).status_code == 404


async def test_list_is_sorted_by_updated_at_desc(client, auth):
    h = await auth("carol")
    first = (await client.post("/api/conversations", headers=h)).json()["id"]
    second = (await client.post("/api/conversations", headers=h)).json()["id"]
    listed = (await client.get("/api/conversations", headers=h)).json()
    assert [c["id"] for c in listed][:2] == [second, first]
