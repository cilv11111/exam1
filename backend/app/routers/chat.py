"""SSE 聊天流。"""

import asyncio
from collections.abc import AsyncIterator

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

    busy = (
        await db.execute(
            select(Message).where(
                Message.conversation_id == conv.id, Message.status == "streaming"
            )
        )
    ).scalars().first()
    if busy is not None:
        raise HTTPException(status_code=409, detail="该会话正在生成回复")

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

    upstream_payload = build_payload(
        history,
        content,
        payload.model,
        payload.thinking,
        payload.web_search,
        enable_title=is_first_turn,
    )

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
        aborted = False
        try:
            async for event, data in stream_upstream(upstream_payload, state=state):
                if event == "error":
                    failed = True
                yield sse_format(event, data)
            if not failed:
                yield sse_format("done", {"message_id": message_id, "usage": state.usage})
        except (asyncio.CancelledError, GeneratorExit):
            aborted = True
            raise
        finally:
            status = "aborted" if aborted else ("failed" if failed else "completed")
            await persist_state(
                factory,
                message_id,
                conversation_id,
                state,
                status=status,
                is_first_turn=is_first_turn,
                fallback_title=fallback_title,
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
        assistant.status = status
        if status == "completed" and is_first_turn:
            conv = await session.get(Conversation, conversation_id)
            if conv is not None and conv.title == "新对话":
                title = (state.title or fallback_title).strip()[:MAX_TITLE]
                conv.title = title or fallback_title
        await session.commit()
