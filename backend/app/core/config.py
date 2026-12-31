"""Environment configuration. Every value comes from the environment or the .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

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
    def strip_quotes(cls, value):
        # Hosting dashboards keep the quotes that .env files allow around a value.
        if isinstance(value, str):
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
        return value

    @model_validator(mode="after")
    def check_required(self):
        if not self.mongo_uri.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("MONGO_URI must start with mongodb:// or mongodb+srv://")
        if len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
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
