import pytest
from sqlalchemy import select

from app.models import Conversation, Message, User

pytestmark = pytest.mark.asyncio


async def test_message_defaults_and_cascade(session):
    user = User(username="alice", password_hash="x")
    session.add(user)
    await session.commit()
    await session.refresh(user)

    conv = Conversation(user_id=user.id, title="新对话")
    session.add(conv)
    await session.commit()
    await session.refresh(conv)

    msg = Message(conversation_id=conv.id, role="assistant", content="hi", status="completed")
    session.add(msg)
    await session.commit()

    assert msg.id is not None
    await session.refresh(conv, ["messages"])
    assert conv.messages[0].content == "hi"

    await session.delete(conv)
    await session.commit()

    remaining = (await session.execute(select(Message))).scalars().all()
    assert remaining == []
