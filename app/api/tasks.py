from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import CurrentUser, Db
from app.models import Task
from app.schemas.tasks import PositiveInt64, Sort, TaskInput, TaskStatus, TaskView

router = APIRouter(prefix="/tasks", tags=["Задачи"])


def owned_task(task_id, user_id):
    return (Task.id == task_id, Task.user_id == user_id)


@router.post("", response_model=TaskView, status_code=201)
async def create_task(body: TaskInput, session: Db, user: CurrentUser):
    task = Task(**body.model_dump(), user_id=user.id)
    session.add(task)
    try:
        await session.commit()
    except IntegrityError as error:
        # Внешний ключ проверяет существование категории и её владельца.
        raise HTTPException(404, "Категория не найдена") from error
    return task


@router.get("", response_model=list[TaskView])
async def list_tasks(
    session: Db,
    user: CurrentUser,
    completed: bool | None = None,
    category_id: PositiveInt64 | None = None,
    sort: Sort = "priority",
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=2**63 - 1),
):
    query = select(Task).where(Task.user_id == user.id)
    if completed is not None:
        status = Task.actual_minutes.is_not(None) if completed else Task.actual_minutes.is_(None)
        query = query.where(status)
    if category_id is not None:
        query = query.where(Task.category_id == category_id)
    order = Task.priority.desc() if sort == "priority" else Task.due_date.asc().nulls_last()
    query = query.order_by(order, Task.id).limit(limit).offset(offset)
    return (await session.scalars(query)).all()


@router.get("/{task_id}", response_model=TaskView)
async def get_task(task_id: PositiveInt64, session: Db, user: CurrentUser):
    task = await session.scalar(select(Task).where(*owned_task(task_id, user.id)))
    if task is None:
        raise HTTPException(404, "Задача не найдена")
    return task


async def update_task_fields(session, task_id, user_id, fields):
    query = update(Task).where(*owned_task(task_id, user_id))
    try:
        task = await session.scalar(query.values(**fields).returning(Task))
        if task is None:
            raise HTTPException(404, "Задача не найдена")
        await session.commit()
    except IntegrityError as error:
        raise HTTPException(404, "Категория не найдена") from error
    return task


@router.put("/{task_id}", response_model=TaskView)
async def replace_task(task_id: PositiveInt64, body: TaskInput, session: Db, user: CurrentUser):
    return await update_task_fields(session, task_id, user.id, body.model_dump())


@router.patch("/{task_id}/status", response_model=TaskView)
async def change_status(task_id: PositiveInt64, body: TaskStatus, session: Db, user: CurrentUser):
    return await update_task_fields(session, task_id, user.id, body.model_dump())


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: PositiveInt64, session: Db, user: CurrentUser):
    result = await session.execute(delete(Task).where(*owned_task(task_id, user.id)))
    if not result.rowcount:
        raise HTTPException(404, "Задача не найдена")
    await session.commit()
