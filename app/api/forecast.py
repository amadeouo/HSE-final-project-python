from statistics import median

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api.dependencies import CurrentUser, Db
from app.models import Category, Task
from app.schemas.tasks import PositiveInt64

router = APIRouter(tags=["Прогноз"])


class Forecast(BaseModel):
    minutes: float | None
    sample_size: int


@router.get("/forecast")
async def forecast(
    session: Db, user: CurrentUser, category_id: PositiveInt64 | None = None
) -> Forecast:
    """Оценка длительности новой задачи по завершённым задачам владельца."""
    history = select(Task.actual_minutes).where(
        Task.user_id == user.id, Task.actual_minutes.is_not(None)
    )
    if category_id is not None:
        category = await session.scalar(select(Category.id).where(
            Category.id == category_id, Category.user_id == user.id
        ))
        if category is None:
            raise HTTPException(404, "Категория не найдена")
        durations = (await session.scalars(
            history.where(Task.category_id == category_id)
        )).all()
        if durations:
            return Forecast(minutes=median(durations), sample_size=len(durations))

    # Для новой категории используем общую историю этого пользователя.
    durations = (await session.scalars(history)).all()
    return Forecast(
        minutes=median(durations) if durations else None,
        sample_size=len(durations),
    )
