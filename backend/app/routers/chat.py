"""SSE 聊天流。"""

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models import Conversation, Message, User, utcnow
from app.routers.conversations import get_owned_conversation, list_messages
from app.schemas import ChatRequest
from app.services.deepseek import StreamState, sse_format, stream_upstream
from app.services.history import build_payload

router = APIRouter(prefix="/chat", tags=["chat"])

MAX_CONTENT = 20000
MAX_TITLE = 100
FALLBACK_TITLE_LEN = 20

# 同一会话正在生成的锁，放在进程内存里。
# 不能用数据库 status 判定：客户端断开时落库可能被打断，留下僵尸记录会把会话永久锁死。
_active_streams: set[int] = set()


def _date_preamble() -> str:
    """给模型注入当天日期，否则它不知道"今天"是哪天，联网搜索会引用过期年份。"""
    now = datetime.now()
    return (
        f"[当前日期：{now.year}年{now.month}月{now.day}日。"
        f"涉及时间、新闻、股价等时效性问题时，请以此为准。]"
    )


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="消息不能为空")
    if len(content) > MAX_CONTENT:
        raise HTTPException(status_code=400, detail="消息过长")

    conv = await get_owned_conversation(payload.conversation_id, user, db)

    if conv.id in _active_streams:
        raise HTTPException(status_code=409, detail="该会话正在生成回复")

    # 历史里可能残留上次中断留下的空 streaming 记录，先收敛掉，避免被拼进上下文。
    stale = (
        await db.execute(
            select(Message).where(
                Message.conversation_id == conv.id, Message.status == "streaming"
            )
        )
    ).scalars().all()
    for item in stale:
        item.status = "aborted"

    history = list(await list_messages(db, conv.id))
    is_first_turn = not history and conv.title == "新对话"

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=content,
        model=payload.model,
        thinking=payload.thinking,
        web_search=payload.web_search,
        status="completed",
    )
    db.add(user_msg)
    conv.updated_at = utcnow()
    await db.commit()

    assistant = Message(conversation_id=conv.id, role="assistant", content="", status="streaming")
    db.add(assistant)
    await db.commit()
    await db.refresh(assistant)

    preamble = _date_preamble()
    upstream_payload = build_payload(
        history,
        f"{preamble}\n\n{content}",
        payload.model,
        payload.thinking,
        payload.web_search,
        enable_title=is_first_turn,
    )

    _active_streams.add(conv.id)

    return StreamingResponse(
        make_event_stream(
            upstream_payload=upstream_payload,
            message_id=assistant.id,
            conversation_id=conv.id,
            factory=request.app.state.session_factory,
            is_first_turn=is_first_turn,
            fallback_title=content[:FALLBACK_TITLE_LEN],
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def make_event_stream(
    *,
    upstream_payload: dict,
    message_id: int,
    conversation_id: int,
    factory,
    is_first_turn: bool,
    fallback_title: str,
) -> AsyncIterator[str]:
    async def generate() -> AsyncIterator[str]:
        state = StreamState()
        failed = False
        try:
            async for event, data in stream_upstream(upstream_payload, state=state):
                if event == "error":
                    failed = True
                yield sse_format(event, data)
            if not failed:
                yield sse_format("done", {"message_id": message_id, "usage": state.usage})
        except BaseException:
            # 客户端断开（CancelledError / GeneratorExit）也走这里，
            # 已收到的内容必须落库，否则切页面就丢记录。
            failed = True
            raise
        finally:
            _active_streams.discard(conversation_id)
            status = "failed" if failed else "completed"
            # shield：落库关键，不能被外层取消连带打断。
            await asyncio.shield(
                persist_state(
                    factory,
                    message_id,
                    conversation_id,
                    state,
                    status=status,
                    is_first_turn=is_first_turn,
                    fallback_title=fallback_title,
                )
            )

    return generate()


async def persist_state(
    factory,
    message_id: int,
    conversation_id: int,
    state: StreamState,
    *,
    status: str,
    is_first_turn: bool,
    fallback_title: str,
) -> None:
    from app.db import AsyncSessionLocal

    factory = factory or AsyncSessionLocal
    async with factory() as session:
        assistant = await session.get(Message, message_id)
        if assistant is None:
            return
        assistant.content = state.content
        assistant.reasoning_content = state.reasoning_content or None
        assistant.server_tool_calls = state.server_tool_calls or None
        assistant.citations = state.citations or None
        # 空内容的中断不保留，避免污染后续历史拼接
        if status != "failed" or state.content:
            assistant.status = status
        else:
            assistant.status = "aborted"
        if status == "completed" and is_first_turn:
            conv = await session.get(Conversation, conversation_id)
            if conv is not None and conv.title == "新对话":
                title = (state.title or fallback_title).strip()[:MAX_TITLE]
                conv.title = title or fallback_title
        await session.commit()
