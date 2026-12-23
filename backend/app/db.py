"""数据库引擎与会话工厂。"""

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    pass


# 注意：aiomysql 的 ping() 需要 reconnect 参数，与 SQLAlchemy 的 pool_pre_ping 不兼容，
# 因此这里不能开启 pool_pre_ping。
engine = create_async_engine(get_settings().database_url, echo=False)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    from app import models  # noqa: F401  确保模型已注册

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 服务重启后不可能还有真正在进行的流，残留的 streaming 记录一律收敛为 aborted，
    # 否则会话会一直以 409 拒绝新消息。
    from app.models import Message

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Message).where(Message.status == "streaming").values(status="aborted")
        )
        await session.commit()
