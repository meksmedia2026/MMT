from pydantic import EmailStr, Field

from app.models.common import Required, StrictModel


class PasswordChange(StrictModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(min_length=10, max_length=200)


class AdminIn(StrictModel):
    name: Required
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)
