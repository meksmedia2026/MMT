from typing import Literal

from app.models.common import Long, StrictModel


class MessageUpdate(StrictModel):
    status: Literal["new", "read", "replied"]
    note: Long = ""


class QuoteRequestUpdate(StrictModel):
    status: Literal["new", "contacted", "quoted", "closed"]
    note: Long = ""
