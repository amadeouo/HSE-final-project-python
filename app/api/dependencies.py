import time
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuthSession, User
from app.services.auth import ACCESS_SECONDS, fingerprint


async def database(request: Request):
    async with request.app.state.sessions() as session:
        yield session


Db = Annotated[AsyncSession, Depends(database)]
Bearer = Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]


async def current_user(session: Db, bearer: Bearer):
    user = await session.scalar(
        select(User).join(AuthSession).where(
            AuthSession.access_hash == fingerprint(bearer.credentials),
            AuthSession.issued_at > time.time() - ACCESS_SECONDS,
        )
    )
    if user is None:
        raise HTTPException(401, "Недействительный токен доступа")
    return user


CurrentUser = Annotated[User, Depends(current_user)]
