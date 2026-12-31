"""Quotations, bills of quantities and the materials price list."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.models.common import Long, OptionalEmail, Required, Short, StrictModel, Text

Money = Annotated[Decimal, Field(ge=0, le=Decimal("100000000000"), decimal_places=2)]
Quantity = Annotated[Decimal, Field(ge=0, le=Decimal("10000000"), decimal_places=3)]
Percent = Annotated[Decimal, Field(ge=0, le=100, decimal_places=2)]

DOCUMENT_TYPES = {
    "quotation": "Quotation",
    "bill_of_quantities": "Bill of Quantities",
    "proforma_invoice": "Proforma Invoice",
}


class MaterialIn(StrictModel):
    name: Required
    category: Required
    unit: Short = "pcs"
    price: Money
    description: Text = ""


class LineItem(StrictModel):
    name: Text = Field(min_length=1)
    category: Short = ""
    description: Text = ""
    unit: Short = ""
    quantity: Quantity
    unit_price: Money


class Section(StrictModel):
    title: Short = ""
    items: list[LineItem] = Field(default_factory=list, max_length=300)


class QuotationIn(StrictModel):
    document_type: Literal["quotation", "bill_of_quantities", "proforma_invoice"] = "quotation"
    status: Literal["draft", "sent", "accepted", "declined"] = "draft"
    client_name: Required
    client_company: Short = ""
    client_email: OptionalEmail = ""
    client_phone: Short = ""
    client_address: Text = ""
    project_title: Short = ""
    project_location: Text = ""
    issue_date: date
    valid_until: date | None = None
    sections: list[Section] = Field(min_length=1, max_length=40)
    discount_type: Literal["none", "percent", "amount"] = "none"
    discount_value: Money = Decimal("0")
    vat_enabled: bool = False
    vat_rate: Percent = Decimal("7.5")
    introduction: Long = ""
    scope: Long = ""
    timeline: Long = ""
    payment_terms: Long = ""
    warranty: Long = ""
    notes: Long = ""
    show_bank_details: bool = False
    quote_request_id: Short = ""
    # Sent back on update so two people cannot overwrite each other's work
    revision: int = 0

    @model_validator(mode="after")
    def check(self):
        if not any(section.items for section in self.sections):
            raise ValueError("add at least one item")
        if self.discount_type == "percent" and self.discount_value > 100:
            raise ValueError("the discount cannot be more than 100%")
        if self.valid_until and self.valid_until < self.issue_date:
            raise ValueError("the valid-until date is before the issue date")
        return self


class StatusIn(StrictModel):
    status: Literal["draft", "sent", "accepted", "declined"]


class EmailIn(StrictModel):
    to: OptionalEmail = Field(min_length=3)
    subject: Required
    message: Long = Field(min_length=1)


class ShareIn(StrictModel):
    days: int = Field(default=14, ge=1, le=90)
