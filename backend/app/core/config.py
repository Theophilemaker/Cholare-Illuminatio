"""All configuration comes from environment variables (see .env.example)."""
import re
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    environment: str = "development"  # development | production
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/cims"
    # Direct (non-pooled) Neon connection, used by Alembic only.
    database_url_direct: str = ""
    app_url: str = "http://localhost:3000"  # public address of the website
    # Encrypts AI keys and 2FA secrets in the database. Generate with: python -m app.cli new-key
    app_encryption_key: str = ""
    cron_secret: str = ""
    # Same value in the website project. It proves that the visitor's address was sent by our own website.
    proxy_secret: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_ssl: bool = False  # True for port 465

    storage_backend: str = "local"  # local | database | s3
    local_storage_dir: str = "storage"
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "auto"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)

    @staticmethod
    def driver_url(url: str) -> str:
        """Neon gives postgresql://... ; SQLAlchemy needs the psycopg driver named."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @model_validator(mode="before")
    @classmethod
    def tidy(cls, data):
        """Values pasted into a web form often bring spaces, quotes or Neon's "psql '...'" with them."""
        if not isinstance(data, dict):
            return data
        out = {}
        for k, v in data.items():
            if isinstance(v, str):
                v = v.strip().strip("\ufeff\u200b").strip("\"'").strip()
                if k.lower().startswith("database_url"):
                    found = re.search(r"postgres(?:ql)?(?:\+psycopg)?://[^\s'\"]+", v)
                    v = found.group(0) if found else v
                if k.lower() in ("environment", "storage_backend"):
                    v = v.lower()
            out[k] = v
        return out

    @model_validator(mode="after")
    def check(self):
        self.app_url = self.app_url.rstrip("/")
        self.database_url = self.driver_url(self.database_url)
        self.database_url_direct = self.driver_url(self.database_url_direct or self.database_url)
        if self.is_production:
            problems = []
            if not self.database_url.startswith("postgresql+psycopg://") or re.search(r"@(localhost|127\.0\.0\.1|HOST)\b", self.database_url):
                problems.append("DATABASE_URL is missing or is not your Neon address")
            if not self.app_encryption_key:
                problems.append("APP_ENCRYPTION_KEY is missing")
            if len(self.cron_secret) < 16:
                problems.append("CRON_SECRET must have at least 16 characters")
            if len(self.proxy_secret) < 16:
                problems.append("PROXY_SECRET must have at least 16 characters")
            if not self.app_url.startswith("https://"):
                problems.append("APP_URL must start with https://")
            if self.storage_backend not in ("s3", "database"):
                problems.append("STORAGE_BACKEND must be s3 or database (Vercel's disk is temporary)")
            if problems:
                raise ValueError("Production configuration is incomplete: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
