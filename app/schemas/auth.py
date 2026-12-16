"""Входные данные и публичные ответы для работы с учётной записью."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Password = Annotated[str, Field(min_length=8, max_length=256)]


class Credentials(BaseModel):
    login: Name
    password: Password


class Registration(Credentials):
    first_name: Name
    last_name: Name


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    login: str
    first_name: str
    last_name: str


class Refresh(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=256)


class PasswordChange(BaseModel):
    old_password: Password
    new_password: Password


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
