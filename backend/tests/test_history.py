from app.models import Message
from app.services.history import build_messages, build_payload, should_declare_tools


def msg(role, content, **kw):
    return Message(conversation_id=1, role=role, content=content, **kw)


def test_plain_history_shape():
    out = build_messages([msg("user", "你好"), msg("assistant", "你好！")], "继续")
    assert out == [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！"},
        {"role": "user", "content": "继续"},
    ]


def test_tools_stay_declared_when_history_has_search():
    old = msg(
        "assistant",
        "答案",
        server_tool_calls=[{"index": 0, "calls": []}],
        reasoning_content="想",
    )
    assert should_declare_tools([old], web_search=False) is True
    payload = build_payload([old], "继续", "deepseek-flash", True, False, False)
    assert payload["tools"] == [{"type": "deepseek_web_search"}]
    assert payload["messages"][0]["reasoning_content"] == "想"
    assert payload["messages"][0]["server_tool_calls"] == [{"index": 0, "calls": []}]


def test_empty_aborted_assistant_is_dropped():
    history = [msg("user", "问"), msg("assistant", "", status="aborted")]
    assert build_messages(history, "再问") == [
        {"role": "user", "content": "问"},
        {"role": "user", "content": "再问"},
    ]


def test_thinking_switch_mapping():
    on = build_payload([], "hi", "deepseek-v4-pro", True, False, False)
    assert on["thinking"] == {"type": "enabled"} and on["reasoning_effort"] == "high"
    off = build_payload([], "hi", "deepseek-v4-pro", False, False, False)
    assert off["thinking"] == {"type": "disabled"} and "reasoning_effort" not in off
    assert "tools" not in off


def test_title_only_for_first_turn():
    assert build_payload([], "hi", "deepseek-flash", False, False, True)["title"] == {
        "enabled": True
    }
    assert "title" not in build_payload(
        [msg("user", "旧")], "hi", "deepseek-flash", False, False, True
    )
