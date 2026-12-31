"""Company, search engine and quotation settings."""
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator

from app.data.nigeria import STATES
from app.models.common import Long, OptionalEmail, Required, Short, StrictModel, Text, Url


class CompanyIn(StrictModel):
    name: Required
    short_name: Short = ""
    tagline: Text = ""
    description: Text = ""
    alternate_names: list[Short] = Field(default_factory=list, max_length=20)
    phone: Short = ""
    phone_alt: Short = ""
    whatsapp: Short = ""
    email: OptionalEmail = ""
    street: Text = ""
    city: Short = ""
    state: Short = ""
    postal_code: Short = ""
    latitude: Short = ""
    longitude: Short = ""
    hours: Text = ""
    registration_number: Short = ""
    founded_year: Short = ""
    service_areas: list[Short] = Field(default_factory=list, max_length=60)
    instagram: Url = ""
    facebook: Url = ""
    x: Url = ""
    youtube: Url = ""
    tiktok: Url = ""
    linkedin: Url = ""
    google_business: Url = ""
    logo_url: Url = ""
    icon_url: Url = ""
    share_image_url: Url = ""

    @field_validator("service_areas")
    @classmethod
    def known_states(cls, value: list[str]) -> list[str]:
        unknown = [v for v in value if v not in STATES]
        if unknown:
            raise ValueError(f"unknown state {unknown[0]}")
        return value

    @field_validator("latitude", "longitude")
    @classmethod
    def coordinates(cls, value: str) -> str:
        if value:
            try:
                ok = -180 <= float(value) <= 180
            except ValueError:
                ok = False
            if not ok:
                raise ValueError("enter a number such as 6.6018")
        return value


class SeoIn(StrictModel):
    google_verification: Short = ""
    bing_verification: Short = ""
    yandex_verification: Short = ""
    keywords: list[Short] = Field(default_factory=list, max_length=60)
    allow_ai_crawlers: bool = True


class NotificationsIn(StrictModel):
    recipient: OptionalEmail = ""
    notify_messages: bool = True
    notify_quote_requests: bool = True
    notify_testimonials: bool = True


class QuotationSettingsIn(StrictModel):
    prefix: Short = "MMT"
    vat_enabled: bool = False
    vat_rate: Decimal = Field(default=Decimal("7.5"), ge=0, le=100, decimal_places=2)
    validity_days: int = Field(default=14, ge=1, le=365)
    payment_terms: Long = ""
    warranty: Long = ""
    notes: Long = ""
    bank_name: Short = ""
    account_name: Short = ""
    account_number: Short = ""
    signatory_name: Short = ""
    signatory_title: Short = ""
    tax_id: Short = ""


SectionName = Literal["company", "seo", "notifications", "quotation"]
SECTION_MODELS = {
    "company": CompanyIn,
    "seo": SeoIn,
    "notifications": NotificationsIn,
    "quotation": QuotationSettingsIn,
}
