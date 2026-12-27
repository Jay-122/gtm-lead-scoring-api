"""Settings loaded from environment variables.

No secrets live in code. Locally the API falls back to SQLite so it runs
with zero setup; in Docker, DATABASE_URL points at PostgreSQL.
"""

import os
from dataclasses import dataclass


def normalize_database_url(url: str) -> str:
    """Neon/Render `postgres://` ya `postgresql://` dete hain.

    SQLAlchemy 2.0 ko driver ke saath wala naam chahiye, isliye
    psycopg2 driver jod dete hain. SQLite URL waise ka waisa.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./leads.db"
    api_key: str = ""  # empty = auth disabled (local dev only)
    rate_limit_per_minute: int = 120  # 0 disables rate limiting
    environment: str = "development"
    notifications_enabled: bool = False
    slack_webhook_url: str = ""
    hubspot_api_key: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "database_url", normalize_database_url(self.database_url)
        )

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.getenv("DATABASE_URL", "sqlite:///./leads.db"),
            api_key=os.getenv("API_KEY", ""),
            rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "120")),
            environment=os.getenv("ENVIRONMENT", "development"),
            notifications_enabled=os.getenv("NOTIFICATIONS_ENABLED", "false").lower() == "true",
            slack_webhook_url=os.getenv("SLACK_WEBHOOK_URL", ""),
            hubspot_api_key=os.getenv("HUBSPOT_API_KEY", ""),
        )
