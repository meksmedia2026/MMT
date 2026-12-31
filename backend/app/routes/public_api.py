"""Public JSON reads and the three visitor forms."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from fastapi.exceptions import RequestValidationError

from app.core.database import get_db, utcnow
from app.core.security import client_ip, throttle
from app.data.nigeria import QUOTE_EXTRAS, STATES
from app.models.common import Contact, Long, Required
from app.services import content, storage
from app.services.email import notify_owner

router = APIRouter(prefix="/api")
MB = 1024 * 1024


class _Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    state: Required

    @field_validator("state")
    @classmethod
    def known_state(cls, value: str) -> str:
        if value not in STATES:
            raise ValueError("choose a state from the list")
        return value


class MessageForm(_Form):
    name: Required
    contact: Contact
    message: Long = Field(min_length=1, max_length=5000)


class QuoteForm(_Form):
    fullname: Required
    contact: Contact
    service: Required
    extras: list[str]
    date: str
    details: Long = Field(max_length=5000)

    @field_validator("extras")
    @classmethod
    def known_extras(cls, value: list[str]) -> list[str]:
        return [v for v in QUOTE_EXTRAS if v in value]

    @field_validator("date")
    @classmethod
    def valid_date(cls, value: str) -> str:
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                raise ValueError("choose a valid date") from None
        return value


class ReviewForm(_Form):
    name: Required
    rating: int = Field(ge=1, le=5)
    text: Long = Field(min_length=10, max_length=2000)


def _check(model, **values):
    try:
        return model(**values)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


def _reply_address(contact: str) -> str:
    return contact if "@" in contact else ""


async def _limit(request: Request, form: str) -> None:
    await throttle(f"form:{form}:{client_ip(request)}", 6, 3600, "You have sent several entries already. Please try again in an hour, or call us")


@router.get("/services")
async def list_services():
    return await content.services()


@router.get("/faqs")
async def list_faqs():
    return await content.faqs()


@router.get("/testimonials")
async def list_testimonials():
    return await content.testimonials()


@router.get("/gallery")
async def list_gallery():
    media = await content.media()
    return {"photos": [m for m in media if m["type"] == "image"], "videos": [m for m in media if m["type"] == "video"]}


@router.get("/about")
async def about():
    page = await content.page_fields("about")
    return {"mission": page["mission"], "vision": page["vision"], "history": page["history"], "team": await content.team()}


@router.post("/contact", status_code=201)
async def send_message(
    request: Request, tasks: BackgroundTasks,
    name: Annotated[str, Form()] = "", contact: Annotated[str, Form()] = "", state: Annotated[str, Form()] = "",
    message: Annotated[str, Form()] = "", website: Annotated[str, Form()] = "",
):
    form = _check(MessageForm, name=name, contact=contact, state=state, message=message)
    if website:  # hidden field that only automated senders fill in
        return {"message": "Message sent"}
    await _limit(request, "contact")
    await get_db().messages.insert_one({**form.model_dump(), "status": "new", "note": "", "created_at": utcnow(), "updated_at": utcnow()})
    tasks.add_task(
        notify_owner, "messages", f"New message from {form.name}",
        [("Name", form.name), ("Contact", form.contact), ("State", form.state), ("Message", form.message)],
        _reply_address(form.contact),
    )
    return {"message": "Message sent"}


@router.post("/quote", status_code=201)
async def request_quote(
    request: Request, tasks: BackgroundTasks,
    fullname: Annotated[str, Form()] = "", contact: Annotated[str, Form()] = "", state: Annotated[str, Form()] = "",
    service: Annotated[str, Form()] = "", extras: Annotated[list[str] | None, Form()] = None,
    date: Annotated[str, Form()] = "", details: Annotated[str, Form()] = "", website: Annotated[str, Form()] = "",
):
    form = _check(QuoteForm, fullname=fullname, contact=contact, state=state, service=service, extras=extras or [],
                  date=date, details=details)
    if form.service not in {s["title"] for s in await content.services()}:
        raise HTTPException(422, "Choose a service from the list")
    if website:
        return {"message": "Request sent"}
    await _limit(request, "quote")
    await get_db().quote_requests.insert_one(
        {**form.model_dump(), "status": "new", "note": "", "quotation_id": None, "quotation_number": None,
         "created_at": utcnow(), "updated_at": utcnow()}
    )
    tasks.add_task(
        notify_owner, "quote_requests", f"Quote request: {form.service}, {form.state}",
        [("Name", form.fullname), ("Contact", form.contact), ("Service", form.service), ("State", form.state),
         ("Extras", ", ".join(form.extras)), ("Preferred date", form.date), ("Details", form.details)],
        _reply_address(form.contact),
    )
    return {"message": "Request sent"}


@router.post("/testimonials", status_code=201)
async def send_testimonial(
    request: Request, tasks: BackgroundTasks,
    name: Annotated[str, Form()] = "", state: Annotated[str, Form()] = "", rating: Annotated[str, Form()] = "",
    text: Annotated[str, Form()] = "", website: Annotated[str, Form()] = "",
    file: Annotated[UploadFile | None, File()] = None,
):
    form = _check(ReviewForm, name=name, state=state, rating=rating, text=text)
    if website:
        return {"message": "Review sent"}
    await _limit(request, "testimonial")
    media = None
    if file and file.filename:
        media = await storage.upload(file, f"Review by {form.name}", ("image", "video"), 5 * MB, 50 * MB, "testimonials")
    await get_db().testimonials.insert_one(
        {**form.model_dump(), "media_url": media["url"] if media else "", "media_type": media["type"] if media else "",
         "media_thumbnail": media["thumbnail"] if media else "", "public_id": media["public_id"] if media else "",
         "approved": False, "created_at": utcnow(), "updated_at": utcnow()}
    )
    tasks.add_task(
        notify_owner, "testimonials", f"New review from {form.name} is waiting for approval",
        [("Name", form.name), ("State", form.state), ("Rating", f"{form.rating} out of 5"), ("Review", form.text)],
    )
    return {"message": "Review sent"}
