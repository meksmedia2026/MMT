"""Outgoing email over SMTP."""
import smtplib
import socket
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services import brand
from app.services.content import site_settings

log = get_logger("email")


class EmailError(Exception):
    pass


def _send(message: EmailMessage) -> None:
    settings = get_settings()
    context = ssl.create_default_context()
    if settings.smtp_port == 465:
        server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20, context=context)
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
    with server:
        if settings.smtp_port != 465:
            server.ehlo()
            if server.has_extn("starttls"):
                server.starttls(context=context)
                server.ehlo()
            elif settings.smtp_host not in ("127.0.0.1", "localhost"):
                raise EmailError("The mail server does not offer an encrypted connection")
        if server.has_extn("auth"):
            server.login(settings.smtp_email, settings.smtp_password)
        server.send_message(message)


async def send_email(to: str, subject: str, text: str, html: str | None = None, reply_to: str = "",
                     attachment: tuple[str, bytes] | None = None) -> None:
    settings = get_settings()
    if not settings.email_configured:
        raise EmailError("Email is not set up on this server yet. Add SMTP_EMAIL and SMTP_PASSWORD")
    company = (await site_settings())["company"]
    message = EmailMessage()
    message["From"] = formataddr((company["name"], settings.smtp_email))
    message["To"] = to
    message["Subject"] = " ".join(subject.split())
    if reply_to:
        message["Reply-To"] = reply_to
    message.set_content(text)
    if html:
        message.add_alternative(html, subtype="html")
    if attachment:
        name, data = attachment
        message.add_attachment(data, maintype="application", subtype="pdf", filename=name)
    try:
        await run_in_threadpool(_send, message)
    except smtplib.SMTPAuthenticationError as exc:
        raise EmailError("The mail account refused the sign-in. Check SMTP_EMAIL and SMTP_PASSWORD") from exc
    except smtplib.SMTPRecipientsRefused as exc:
        raise EmailError("The mail server refused that address") from exc
    except socket.gaierror as exc:
        log.error("Mail server name not found: %s", settings.smtp_host)
        raise EmailError("The mail server was not found. Check SMTP_HOST") from exc
    except UnicodeError as exc:
        raise EmailError("SMTP_EMAIL or SMTP_PASSWORD contains a character the mail server cannot accept") from exc
    except (TimeoutError, ConnectionRefusedError) as exc:
        log.error("Mail server unreachable: %s. Free Render services block outgoing email", exc)
        raise EmailError("This server cannot reach the mail server. Render's Free plan blocks outgoing email") from exc
    except (smtplib.SMTPException, OSError) as exc:
        log.error("Email failed: %s", exc)
        raise EmailError("The email could not be sent. Please try again") from exc


async def notify_owner(kind: str, subject: str, rows: list[tuple[str, str]], reply_to: str = "") -> None:
    """Tell the business about a new form entry. The entry is already saved, so a failure is only logged."""
    from app.core.templating import templates

    settings = await site_settings()
    preferences = settings["notifications"]
    recipient = preferences["recipient"] or settings["company"]["email"] or get_settings().smtp_email
    if not preferences[f"notify_{kind}"] or not recipient:
        return
    rows = [(label, value) for label, value in rows if value]
    base = get_settings().base_url
    link = f"{base}/dashboard" if base else ""
    text = "\n".join(f"{label}: {value}" for label, value in rows) + (f"\n\nOpen the dashboard: {link}" if link else "")
    html = templates.get_template("emails/notification.html").render(
        subject=subject, rows=rows, link=link, company=settings["company"],
        logo=f"{base}{brand.active().logo_url}" if base.startswith("https://") else "",
    )
    try:
        await send_email(recipient, subject, text, html, reply_to)
    except EmailError as exc:
        log.error("Owner notification not sent: %s", exc)
