"""请求/响应模型。"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RegisterRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    updated_at: datetime


class ConversationRename(BaseModel):
    title: str


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str | None = None
    reasoning_content: str | None = None
    citations: list | None = None
    model: str | None = None
    thinking: bool | None = None
    web_search: bool | None = None
    status: str
    created_at: datetime


class ChatRequest(BaseModel):
    conversation_id: int
    content: str
    model: Literal["deepseek-flash", "deepseek-v4-pro"] = "deepseek-flash"
    thinking: bool = False
    web_search: bool = False
