"""All settings come from environment variables - no secrets in the code."""
import os
from datetime import timedelta


def _database_url():
    # EXTERNAL_DATABASE_URL (optional, e.g. Neon) wins over Render's own database.
    url = os.getenv("EXTERNAL_DATABASE_URL") or os.getenv("DATABASE_URL") or ""
    url = url.strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Config:
    PRODUCTION = os.getenv("APP_ENV", "production") == "production"
    SECRET_KEY = os.getenv("SECRET_KEY", "")

    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,   # recover quietly if the database restarted
        "pool_size": 5,
        "max_overflow": 5,
        "pool_recycle": 280,
        # prepare_threshold=None keeps us compatible with pooled connections (Neon)
        "connect_args": {"connect_timeout": 15, "prepare_threshold": None},
    }

    SESSION_COOKIE_NAME = "dw_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = PRODUCTION
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)

    MAX_PDF_BYTES = int(os.getenv("MAX_PDF_MB", "10")) * 1024 * 1024
    MAX_CONTENT_LENGTH = MAX_PDF_BYTES + 512 * 1024
    MAX_RESTORE_BYTES = 200 * 1024 * 1024
    MAX_FORM_MEMORY_SIZE = 512 * 1024
    DATABASE_LIMIT_BYTES = 1024 ** 3  # free Render Postgres and free Neon: 1 GB

    @staticmethod
    def validate(cfg):
        if not cfg["SQLALCHEMY_DATABASE_URI"]:
            raise RuntimeError("DATABASE_URL is not set")
        if len(cfg["SECRET_KEY"]) < 32:
            raise RuntimeError("SECRET_KEY must be set to a random value of 32+ characters")
