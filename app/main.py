"""Точка входа в API планировщика задач."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.auth import router as auth_router
from app.db.connection import application_engine, migrate


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(migrate)
    engine = application_engine()
    app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Планировщик задач", lifespan=lifespan)
app.include_router(auth_router)
