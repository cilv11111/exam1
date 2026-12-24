"""应用装配。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import AsyncSessionLocal, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


def create_app() -> FastAPI:
    from app.routers import auth, chat, conversations

    app = FastAPI(title="DeepSeek Chat API", lifespan=lifespan)
    app.state.session_factory = AsyncSessionLocal
    app.include_router(auth.router, prefix="/api")
    app.include_router(conversations.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    return app


app = create_app()
