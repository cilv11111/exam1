import json

import httpx

from app.services.deepseek import StreamState, sse_format, stream_upstream


def _sse(chunk: dict) -> str:
    return f"data: {json.dumps(chunk)}\n\n"


UPSTREAM = "".join(
    [
        _sse({"choices": [{"delta": {"reasoning_content": "先想"}}]}),
        _sse({"choices": [{"delta": {"reasoning_content": "一想"}}]}),
        _sse({"choices": [{"delta": {"content": "答案"}}]}),
        _sse(
            {
                "choices": [
                    {
                        "delta": {
                            "content": "如下",
                            "annotations": [
                                {"title": "Example", "url": "https://example.com"}
                            ],
                            "server_tool_calls": [
                                {
                                    "index": 0,
                                    "calls": [
                                        {
                                            "id": "srvtoolu_1",
                                            "kind": "search",
                                            "signature": "sig",
                                        }
                                    ],
                                }
                            ],
                            "title": "示例标题",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"total_tokens": 42},
            }
        ),
        "data: [DONE]\n\n",
    ]
)


def _client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_stream_translation():
    async def handler(request):
        return httpx.Response(200, text=UPSTREAM)

    state = StreamState()
    async with _client(handler) as c:
        events = [
            e
            async for e in stream_upstream({"model": "x", "messages": []}, state=state, client=c)
        ]
    assert [e[0] for e in events] == [
        "reasoning",
        "reasoning",
        "content",
        "content",
        "search",
        "citations",
        "title",
    ]
    assert state.reasoning_content == "先想一想"
    assert state.content == "答案如下"
    assert state.citations == [{"title": "Example", "url": "https://example.com"}]
    assert state.server_tool_calls == [
        {"index": 0, "calls": [{"id": "srvtoolu_1", "kind": "search", "signature": "sig"}]}
    ]
    assert state.title == "示例标题"
    assert state.usage == {"total_tokens": 42}


async def test_upstream_429_surfaces_error_event():
    async def handler(request):
        return httpx.Response(429, text="rate limited")

    state = StreamState()
    async with _client(handler) as c:
        events = [
            e async for e in stream_upstream({"model": "x"}, state=state, client=c)
        ]
    assert len(events) == 1
    assert events[0][0] == "error"
    assert events[0][1]["message"].startswith("上游 429")


def test_sse_format():
    out = sse_format("content", {"delta": "你好"})
    assert out.startswith("event: content\n")
    assert out.endswith("\n\n")
    assert json.loads(out.split("data: ", 1)[1].strip()) == {"delta": "你好"}
