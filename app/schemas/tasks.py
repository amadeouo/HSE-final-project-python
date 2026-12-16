from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field

# SQLite хранит идентификаторы и длительность как знаковые 64-битные числа.
PositiveInt64 = Annotated[int, Field(gt=0, le=2**63 - 1)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Sort = Literal["priority", "due_date"]


class CategoryInput(BaseModel):
    name: Title


class CategoryView(CategoryInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class TaskInput(BaseModel):
    title: Title
    description: str = ""
    category_id: PositiveInt64 | None = None
    priority: int = Field(default=1, ge=1, le=5)
    due_date: date | None = None


class TaskStatus(BaseModel):
    actual_minutes: PositiveInt64 | None


class TaskView(TaskInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actual_minutes: int | None

    @computed_field
    @property
    def completed(self) -> bool:
        return self.actual_minutes is not None
