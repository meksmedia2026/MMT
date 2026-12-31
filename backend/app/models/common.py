"""Field types shared by the request models."""
import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE = re.compile(r"^\+?[\d\s\-()]{7,20}$")


class StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


def _url(value: str) -> str:
    if value and not value.startswith(("https://", "/static/")):
        raise ValueError("must start with https://")
    return value


def _contact(value: str) -> str:
    if EMAIL.match(value) or (PHONE.match(value) and sum(c.isdigit() for c in value) >= 7):
        return value
    raise ValueError("enter a valid email address or phone number")


def _email_or_blank(value: str) -> str:
    if value and not EMAIL.match(value):
        raise ValueError("enter a valid email address")
    return value


Short = Annotated[str, StringConstraints(max_length=160)]
Required = Annotated[str, StringConstraints(min_length=1, max_length=160)]
Text = Annotated[str, StringConstraints(max_length=600)]
Long = Annotated[str, StringConstraints(max_length=12000)]
Url = Annotated[str, StringConstraints(max_length=600), AfterValidator(_url)]
Contact = Annotated[str, StringConstraints(min_length=1, max_length=160), AfterValidator(_contact)]
OptionalEmail = Annotated[str, StringConstraints(max_length=160), AfterValidator(_email_or_blank)]
