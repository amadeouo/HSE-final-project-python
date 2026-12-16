from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import CurrentUser, Db
from app.models import Category
from app.schemas.tasks import CategoryInput, CategoryView, PositiveInt64

router = APIRouter(prefix="/categories", tags=["Категории"])


@router.post("", response_model=CategoryView, status_code=201)
async def create_category(body: CategoryInput, session: Db, user: CurrentUser):
    category = Category(user_id=user.id, name=body.name)
    session.add(category)
    try:
        await session.commit()
    except IntegrityError as error:
        raise HTTPException(409, "Категория уже существует") from error
    return category


@router.get("", response_model=list[CategoryView])
async def list_categories(session: Db, user: CurrentUser):
    query = select(Category).where(Category.user_id == user.id).order_by(Category.name)
    return (await session.scalars(query)).all()


@router.get("/{category_id}", response_model=CategoryView)
async def get_category(category_id: PositiveInt64, session: Db, user: CurrentUser):
    category = await session.scalar(select(Category).where(
        Category.id == category_id, Category.user_id == user.id
    ))
    if category is None:
        raise HTTPException(404, "Категория не найдена")
    return category


@router.put("/{category_id}", response_model=CategoryView)
async def rename_category(
    category_id: PositiveInt64, body: CategoryInput, session: Db, user: CurrentUser
):
    query = update(Category).where(Category.id == category_id, Category.user_id == user.id)
    try:
        category = await session.scalar(query.values(name=body.name).returning(Category))
        if category is None:
            raise HTTPException(404, "Категория не найдена")
        await session.commit()
    except IntegrityError as error:
        raise HTTPException(409, "Категория уже существует") from error
    return category


@router.delete("/{category_id}", status_code=204)
async def delete_category(category_id: PositiveInt64, session: Db, user: CurrentUser):
    query = delete(Category).where(Category.id == category_id, Category.user_id == user.id)
    try:
        result = await session.execute(query)
        if not result.rowcount:
            raise HTTPException(404, "Категория не найдена")
        await session.commit()
    except IntegrityError as error:
        raise HTTPException(409, "В категории остались задачи") from error
