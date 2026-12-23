import json

import httpx
import pytest

pytestmark = pytest.mark.asyncio


def _sse(chunk: dict) -> str:
    return f"data: {json.dumps(chunk)}\n\n"


def _upstream_stream(*chunks: dict) -> str:
    out = "".join(_sse(c) for c in chunks)
    return out + "data: [DONE]\n\n"


NORMAL = _upstream_stream(
    {"choices": [{"delta": {"reasoning_content": "先想"}}]},
    {"choices": [{"delta": {"content": "答案"}}]},
    {"choices": [{"delta": {"content": "如下", "title": "自动标题"}, "finish_reason": "stop"}]},
)


@pytest.fixture
def mock_upstream(monkeypatch):
    """把 services.deepseek 的 httpx.AsyncClient 换成 MockTransport。"""
    body = {"text": NORMAL, "status": 200}

    original = httpx.AsyncClient

    def factory(*args, **kwargs):
        def handler(request):
            return httpx.Response(body["status"], text=body["text"])

        return original(transport=httpx.MockTransport(handler))

    monkeypatch.setattr("app.services.deepseek.httpx.AsyncClient", factory)
    return body


async def _read_stream(client, h, cid, content="hi"):
    async with client.stream(
        "POST",
        "/api/chat/stream",
        headers=h,
        json={
            "conversation_id": cid,
            "content": content,
            "model": "deepseek-flash",
            "thinking": True,
            "web_search": False,
        },
    ) as r:
        return "".join([chunk async for chunk in r.aiter_text()])


async def test_stream_persists_completed_message(client, auth, mock_upstream):
    h = await auth("alice")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    body = await _read_stream(client, h, cid)
    assert "event: content" in body and "event: done" in body

    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["model"] == "deepseek-flash" and msgs[0]["thinking"] is True
    assert msgs[1]["status"] == "completed"
    assert msgs[1]["reasoning_content"] == "先想"
    assert msgs[1]["content"] == "答案如下"


async def test_title_saved_on_first_turn(client, auth, mock_upstream):
    h = await auth("bob")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    await _read_stream(client, h, cid)
    convs = (await client.get("/api/conversations", headers=h)).json()
    assert convs[0]["title"] == "自动标题"


async def test_conflict_while_streaming(client, auth):
    """内存锁：同一会话有活跃流时再发请求应 409。"""
    from app.routers import chat as chat_module

    h = await auth("carol")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    chat_module._active_streams.add(cid)
    try:
        r = await client.post(
            "/api/chat/stream",
            headers=h,
            json={"conversation_id": cid, "content": "hi", "model": "deepseek-flash"},
        )
        assert r.status_code == 409
    finally:
        chat_module._active_streams.discard(cid)


async def test_stale_streaming_record_does_not_block(client, auth, session_factory, mock_upstream):
    """库里残留的 streaming 记录（旧版僵尸）不该再锁死会话。"""
    from app.models import Message

    h = await auth("carol2")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    async with session_factory() as s:
        s.add(Message(conversation_id=cid, role="assistant", content="", status="streaming"))
        await s.commit()
    body = await _read_stream(client, h, cid)
    assert "event: done" in body


async def test_upstream_error_marks_failed(client, auth, mock_upstream):
    mock_upstream["status"] = 500
    mock_upstream["text"] = "boom"
    h = await auth("dave")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    body = await _read_stream(client, h, cid)
    assert "event: error" in body

    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    # 上游直接失败、没有任何内容，标为 aborted（不污染历史）
    assert msgs[1]["status"] in {"failed", "aborted"}
    assert msgs[1]["content"] == ""
