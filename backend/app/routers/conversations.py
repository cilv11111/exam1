"""会话 CRUD。"""

from collections.abc import Sequence

from fastapi import APIRouter, Depends
from fastapi import HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models import Conversation, Message, User, utcnow
from app.schemas import (
    ConversationOut,
    ConversationRename,
    MessageOut,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])

MAX_TITLE = 100


async def get_owned_conversation(
    conversation_id: int, user: User, db: AsyncSession
) -> Conversation:
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id, Conversation.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


async def list_messages(db: AsyncSession, conversation_id: int) -> Sequence[Message]:
    return (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        )
    ).scalars().all()


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(Conversation)
            .where(Conversation.user_id == user.id)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        )
    ).scalars().all()
    return rows


@router.post("", response_model=ConversationOut)
async def create_conversation(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    conv = Conversation(user_id=user.id, title="新对话")
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


@router.patch("/{conversation_id}", response_model=ConversationOut)
async def rename_conversation(
    conversation_id: int,
    payload: ConversationRename,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    title = payload.title.strip()
    if not title or len(title) > MAX_TITLE:
        raise HTTPException(status_code=400, detail="标题需为 1-100 个字符")
    conv = await get_owned_conversation(conversation_id, user, db)
    conv.title = title
    conv.updated_at = utcnow()
    await db.commit()
    await db.refresh(conv)
    return conv


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await get_owned_conversation(conversation_id, user, db)
    await db.delete(conv)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_owned_conversation(conversation_id, user, db)
    return await list_messages(db, conversation_id)
