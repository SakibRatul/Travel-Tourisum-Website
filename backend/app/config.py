"""Settings, read from environment variables (or a .env file).

Nothing secret is ever written in the code: database passwords, the admin
token and the hashing key all come from the environment.
"""
import os
import secrets
from functools import lru_cache


def _load_dotenv(path: str = ".env") -> None:
    """Minimal .env loader (KEY=VALUE lines) so no extra package is needed."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class Settings:
    def __init__(self) -> None:
        _load_dotenv()
        # Any SQLAlchemy URL works, so the database can be chosen later:
        #   sqlite:///./travelista.db                         (default, for testing)
        #   postgresql+psycopg://user:pass@host:5432/travelista
        #   mysql+pymysql://user:pass@host:3306/travelista
        #   oracle+oracledb://user:pass@host:1521/?service_name=XEPDB1
        #   mssql+pyodbc://user:pass@dsn
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite:///./travelista.db")

        # Websites allowed to call the API from a browser (comma separated).
        self.allowed_origins: list[str] = [
            o.strip().rstrip("/") for o in os.getenv(
                "ALLOWED_ORIGINS", "https://sakibratul.github.io"
            ).split(",") if o.strip()
        ]

        # Long random string used to hash visitor IP addresses (privacy) –
        # set it in production so hashes stay stable across restarts.
        self.secret_key: str = os.getenv("SECRET_KEY") or secrets.token_hex(32)

        # Bearer token for the read-only admin endpoints. Empty = admin API switched off.
        self.admin_token: str = os.getenv("ADMIN_TOKEN", "")

        # Abuse limits
        self.rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "5"))
        self.max_body_bytes: int = int(os.getenv("MAX_BODY_BYTES", "16384"))

        # Host names this API answers to (comma separated), e.g. api.example.com.
        # Empty = any. Setting it blocks Host-header attacks.
        self.allowed_hosts: list[str] = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "").split(",") if h.strip()]

        # Interactive API docs are handy in development, off in production.
        self.enable_docs: bool = os.getenv("ENABLE_DOCS", "false").lower() == "true"

    def problems(self) -> list[str]:
        """Human-readable warnings about an unsafe or incomplete configuration."""
        out = []
        if not os.getenv("SECRET_KEY"):
            out.append("SECRET_KEY is not set: IP hashes change on every restart.")
        elif len(self.secret_key) < 32:
            out.append("SECRET_KEY is shorter than 32 characters.")
        if self.admin_token and len(self.admin_token) < 32:
            out.append("ADMIN_TOKEN is shorter than 32 characters: use a long random value.")
        if self.database_url.startswith("sqlite"):
            out.append("Using SQLite: fine for testing, use PostgreSQL/MySQL in production.")
        if self.enable_docs:
            out.append("ENABLE_DOCS is on: switch it off in production.")
        if "*" in self.allowed_origins:
            out.append("ALLOWED_ORIGINS contains '*': any website could call the API.")
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()
