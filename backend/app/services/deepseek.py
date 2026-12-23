"""上游 SSE 解析与事件翻译。"""

import json
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field

import httpx

from app.config import get_settings

ERROR_TEXT = {
    401: "上游 401：服务端密钥无效",
    403: "上游 403：服务端密钥无权限",
    429: "上游 429：请求过于频繁",
}


@dataclass
class StreamState:
    content: str = ""
    reasoning_content: str = ""
    server_tool_calls: list[dict] = field(default_factory=list)
    citations: list[dict] = field(default_factory=list)
    title: str | None = None
    usage: dict = field(default_factory=dict)


def sse_format(event: str, data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _error_message(status_code: int) -> str:
    if status_code in ERROR_TEXT:
        return ERROR_TEXT[status_code]
    return f"上游 {status_code}：请求失败"


async def stream_upstream(
    payload: dict,
    *,
    state: StreamState,
    client: httpx.AsyncClient | None = None,
) -> AsyncIterator[tuple[str, object]]:
    settings = get_settings()
    own_client = client is None
    if client is None:
        client = httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=300.0))

    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with client.stream("POST", url, json=payload, headers=headers) as resp:
            if resp.status_code >= 400:
                body = (await resp.aread()).decode("utf-8", "ignore")
                yield "error", {"message": f"{_error_message(resp.status_code)} {body[:200]}"}
                return

            buffer = ""
            async for line in resp.aiter_lines():
                if line == "":
                    buffer = ""
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[len("data:") :].strip()
                if data == "[DONE]":
                    return
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                for event in _handle_chunk(chunk, state):
                    yield event
    except httpx.RequestError as exc:
        yield "error", {"message": f"上游连接失败：{exc.__class__.__name__}"}
    finally:
        if own_client and client is not None:
            await client.aclose()


def _handle_chunk(chunk: dict, state: StreamState) -> Iterator[tuple[str, object]]:
    choices = chunk.get("choices") or []
    if chunk.get("usage"):
        state.usage = chunk["usage"]
    if not choices:
        return
    delta = choices[0].get("delta") or {}

    reasoning = delta.get("reasoning_content")
    if reasoning:
        state.reasoning_content += reasoning
        yield "reasoning", {"delta": reasoning}

    content = delta.get("content")
    if content:
        state.content += content
        yield "content", {"delta": content}

    server_tool_calls = delta.get("server_tool_calls")
    if server_tool_calls:
        state.server_tool_calls = server_tool_calls
        count = sum(len(step.get("calls", [])) for step in server_tool_calls)
        yield "search", {"status": "done", "count": count}

    annotations = delta.get("annotations")
    if annotations:
        state.citations = annotations
        yield "citations", annotations

    title = delta.get("title")
    if title:
        state.title = title
        yield "title", {"title": title}
