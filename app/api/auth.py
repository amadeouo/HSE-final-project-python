"""Регистрация, аутентификация и управление сеансами."""

import asyncio
import time

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import CurrentUser, Db
from app.models import AuthSession, User
from app.schemas.auth import Credentials, PasswordChange, Profile, Refresh
from app.schemas.auth import Registration, Tokens
from app.services.auth import REFRESH_SECONDS, fingerprint, hash_password, issue, matches

router = APIRouter(prefix="/auth", tags=["Учётная запись"])


@router.post("/register", response_model=Profile, status_code=201)
async def register(body: Registration, session: Db):
    user = User(
        **body.model_dump(exclude={"password"}),
        password_hash=await asyncio.to_thread(hash_password, body.password),
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise HTTPException(409, "Логин уже занят") from error
    return user


@router.post("/login")
async def login(body: Credentials, session: Db) -> Tokens:
    user = await session.scalar(select(User).where(User.login == body.login))
    if user is None or not await asyncio.to_thread(matches, body.password, user.password_hash):
        raise HTTPException(401, "Неверный логин или пароль")
    # Перед выдачей токенов убеждаемся, что пароль не сменили параллельно.
    unchanged = await session.execute(
        update(User).where(User.id == user.id, User.password_hash == user.password_hash)
        .values(password_hash=user.password_hash)
    )
    if not unchanged.rowcount:
        raise HTTPException(401, "Пароль изменился, повторите вход")
    tokens = issue(session, user.id)
    await session.commit()
    return tokens


@router.post("/refresh")
async def refresh(body: Refresh, session: Db) -> Tokens:
    # Удаление прежней пары и выдача новой выполняются в одной транзакции.
    user_id = await session.scalar(
        delete(AuthSession).where(
            AuthSession.refresh_hash == fingerprint(body.refresh_token),
            AuthSession.issued_at > time.time() - REFRESH_SECONDS,
        ).returning(AuthSession.user_id)
    )
    if user_id is None:
        raise HTTPException(401, "Недействительный токен обновления")
    tokens = issue(session, user_id)
    await session.commit()
    return tokens


@router.get("/me", response_model=Profile)
async def profile(user: CurrentUser):
    return user


@router.post("/password", status_code=204)
async def change_password(body: PasswordChange, user: CurrentUser, session: Db):
    if not await asyncio.to_thread(matches, body.old_password, user.password_hash):
        raise HTTPException(403, "Неверный текущий пароль")
    new_hash = await asyncio.to_thread(hash_password, body.new_password)
    changed = await session.execute(
        update(User).where(User.id == user.id, User.password_hash == user.password_hash)
        .values(password_hash=new_hash)
    )
    if not changed.rowcount:
        raise HTTPException(409, "Пароль уже изменился")
    await session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    await session.commit()
