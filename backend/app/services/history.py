"""上游请求体与历史拼装。"""

from collections.abc import Sequence

from app.models import Message

TOOLS = [{"type": "deepseek_web_search"}]


def _is_empty_failed_assistant(msg: Message) -> bool:
    return (
        msg.role == "assistant"
        and not (msg.content or "").strip()
        and msg.status in {"aborted", "failed"}
    )


def build_messages(history: Sequence[Message], pending_content: str) -> list[dict]:
    out: list[dict] = []
    for msg in history:
        if _is_empty_failed_assistant(msg):
            continue
        item: dict = {"role": msg.role, "content": msg.content or ""}
        if msg.role == "assistant":
            if msg.reasoning_content:
                item["reasoning_content"] = msg.reasoning_content
            if msg.server_tool_calls:
                item["server_tool_calls"] = msg.server_tool_calls
        out.append(item)
    out.append({"role": "user", "content": pending_content})
    return out


def should_declare_tools(history: Sequence[Message], web_search: bool) -> bool:
    if web_search:
        return True
    return any(msg.role == "assistant" and msg.server_tool_calls for msg in history)


def build_payload(
    history: Sequence[Message],
    pending_content: str,
    model: str,
    thinking: bool,
    web_search: bool,
    enable_title: bool,
) -> dict:
    payload: dict = {
        "model": model,
        "messages": build_messages(history, pending_content),
        "stream": True,
    }
    if thinking:
        payload["thinking"] = {"type": "enabled"}
        payload["reasoning_effort"] = "high"
    else:
        payload["thinking"] = {"type": "disabled"}
    if should_declare_tools(history, web_search):
        payload["tools"] = TOOLS
    if enable_title and not history:
        payload["title"] = {"enabled": True}
    return payload
