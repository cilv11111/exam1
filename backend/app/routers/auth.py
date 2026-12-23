"""注册、登录、当前用户。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models import User
from app.schemas import RegisterRequest, TokenResponse, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

MIN_PASSWORD = 6
MAX_PASSWORD_BYTES = 72


def _validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise HTTPException(status_code=400, detail=f"密码至少 {MIN_PASSWORD} 位")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise HTTPException(status_code=400, detail="密码过长")


async def _get_user(db: AsyncSession, username: str) -> User | None:
    return (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()


@router.post("/register", response_model=TokenResponse)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    _validate_password(payload.password)
    if await _get_user(db, payload.username) is not None:
        raise HTTPException(status_code=409, detail="用户名已被占用")
    user = User(username=payload.username, password_hash=hash_password(payload.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.id), username=user.username)


@router.post("/login", response_model=TokenResponse)
async def login(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    _validate_password(payload.password)
    user = await _get_user(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误"
        )
    return TokenResponse(access_token=create_access_token(user.id), username=user.username)


@router.get("/me", response_model=UserOut)
async def me(current: User = Depends(get_current_user)):
    return current
