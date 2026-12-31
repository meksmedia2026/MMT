"""Environment configuration. Every value comes from the environment or the .env file."""
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.logging import get_logger

log = get_logger("config")
BACKEND_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = BACKEND_DIR / "templates"
STATIC_DIR = BACKEND_DIR / "static"
DIST_DIR = STATIC_DIR / "dist"


class ConfigurationError(RuntimeError):
    """A setting is missing or wrong. The message names it and never repeats its value."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,  # a blank value means "not set", so the default applies
    )

    # Same variable names as the original project
    mongo_uri: str
    secret_key: str
    cloudinary_url: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_email: str = ""
    smtp_password: str = ""
    ping_platforms: str = ""
    upstash_redis_url: str = ""
    upstash_redis_token: str = ""
    openai_api_key: str = ""
    admin_email: str = ""
    admin_password: str = ""

    # New
    mongo_db_name: str = "meksmediatech"
    site_url: str = ""
    render_external_url: str = ""
    openai_model: str = "gpt-4o-mini"

    @field_validator("*", mode="before")
    @classmethod
    def clean_pasted_value(cls, value, info):
        # Hosting dashboards keep quotes, odd spaces and a pasted "NAME=" as part of the value.
        if isinstance(value, str):
            value = value.replace("\u00a0", " ").strip()
            value = re.sub(rf"^{info.field_name}\s*=\s*", "", value, flags=re.IGNORECASE)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
        return value

    # Optional features never stop the website. A value that cannot work is reported by name and left out.

    @field_validator("smtp_port", mode="before")
    @classmethod
    def usable_port(cls, value):
        if str(value).isdigit() and 0 < int(value) < 65536:
            return value
        log.error("SMTP_PORT must be a number. Using 587")
        return 587

    @field_validator("cloudinary_url")
    @classmethod
    def usable_cloudinary(cls, value: str) -> str:
        if not value or re.fullmatch(r"cloudinary://[^:@/\s<>]+:[^@/\s<>]+@[\w-]+(\?\S*)?/?", value):
            return value
        log.error("CLOUDINARY_URL must look like cloudinary://KEY:SECRET@CLOUDNAME. Uploads are off until it is corrected")
        return ""

    @field_validator("upstash_redis_url")
    @classmethod
    def usable_redis(cls, value: str) -> str:
        try:
            parts = urlsplit(value)
            valid = parts.scheme in ("redis", "rediss") and parts.hostname and (parts.port or True)
        except ValueError:
            valid = False
        if value and not valid:
            log.error("UPSTASH_REDIS_URL must look like rediss://default:PASSWORD@HOST:6379. Continuing without a cache")
            return ""
        return value

    @field_validator("site_url")
    @classmethod
    def full_address(cls, value: str) -> str:
        if value and "://" not in value:
            local = value.startswith(("localhost", "127.0.0.1"))
            return f"{'http' if local else 'https'}://{value}"
        return value

    @model_validator(mode="after")
    def check_required(self):
        if not self.mongo_uri.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("MONGO_URI must start with mongodb:// or mongodb+srv://")
        if len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        if not re.fullmatch(r"[\w-]{1,38}", self.mongo_db_name):
            raise ValueError("MONGO_DB_NAME may contain only letters, numbers, hyphens and underscores")
        if self.mongo_db_name.lower() == "enejistats":
            raise ValueError(
                "MONGO_DB_NAME must not be 'enejistats': that database belongs to the EnejiStats platform"
            )
        return self

    @property
    def base_url(self) -> str:
        """Public address used in canonical links, sitemaps and share links."""
        return (self.site_url or self.render_external_url).rstrip("/")

    @property
    def is_public_https(self) -> bool:
        return self.base_url.startswith("https://")

    @property
    def email_configured(self) -> bool:
        return bool(self.smtp_email and self.smtp_password)


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        problems = []
        for error in exc.errors(include_input=False, include_url=False):
            name = "_".join(str(part) for part in error["loc"]).upper()
            message = error["msg"].removeprefix("Value error, ")
            problems.append(f"{name} is missing" if error["type"] == "missing" else f"{name} {message}".strip())
    raise ConfigurationError("; ".join(problems))
