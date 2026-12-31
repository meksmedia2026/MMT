"""Services, FAQs, team members and media."""
from typing import Literal

from pydantic import Field

from app.models.common import Long, Required, Short, StrictModel, Text, Url


class ServiceIn(StrictModel):
    title: Required
    category: Required
    icon: Short = "zap"
    summary: Text = ""
    description: Long = ""
    features: list[Text] = Field(default_factory=list, max_length=30)
    cover_url: Url = ""
    cover_alt: Text = ""
    published: bool = True
    seo_title: Short = ""
    seo_description: Text = ""
    keywords: list[Short] = Field(default_factory=list, max_length=30)


class FaqIn(StrictModel):
    question: Text = Field(min_length=1)
    answer: Long = Field(min_length=1)
    service_id: Short = ""
    published: bool = True


class TeamIn(StrictModel):
    name: Required
    position: Required
    desc: Long = ""
    photo: Url = ""
    published: bool = True


class MediaIn(StrictModel):
    title: Required
    description: Long = ""
    alt: Text = ""
    location: Short = ""
    service_id: Short = ""
    published: bool = True


class ReorderIn(StrictModel):
    ids: list[str] = Field(max_length=500)


class EnhanceIn(StrictModel):
    text: Long = Field(min_length=1)
    kind: Literal["service", "faq", "about", "team", "page", "media"]


class ReviewIn(StrictModel):
    approved: bool


class PageIn(StrictModel):
    fields: dict[str, str | list[dict[str, str]]]
