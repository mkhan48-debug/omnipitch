from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str
    database_url: str
    api_prefix: str
    auto_create_schema: bool
    trusted_auth_proxy: bool
    cors_origins: tuple[str, ...]
    max_frame_window_ms: int
    max_page_size: int
    seed_synthetic_fixture: bool
    redis_url: str
    upload_staging_dir: str
    max_upload_bytes: int

    @classmethod
    def from_environment(cls) -> Settings:
        origins = tuple(
            origin.strip()
            for origin in os.getenv("OMNIPITCH_CORS_ORIGINS", "http://localhost:5173").split(",")
            if origin.strip()
        )
        return cls(
            environment=os.getenv("OMNIPITCH_ENV", "development"),
            database_url=os.getenv("OMNIPITCH_DATABASE_URL", "sqlite:///./omnipitch.db"),
            api_prefix=os.getenv("OMNIPITCH_API_PREFIX", "/api/v1"),
            auto_create_schema=_bool("OMNIPITCH_AUTO_CREATE_SCHEMA", True),
            trusted_auth_proxy=_bool("OMNIPITCH_TRUSTED_AUTH_PROXY", False),
            cors_origins=origins,
            max_frame_window_ms=int(os.getenv("OMNIPITCH_MAX_FRAME_WINDOW_MS", "30000")),
            max_page_size=int(os.getenv("OMNIPITCH_MAX_PAGE_SIZE", "200")),
            seed_synthetic_fixture=_bool("OMNIPITCH_SEED_SYNTHETIC_FIXTURE", True),
            redis_url=os.getenv("OMNIPITCH_REDIS_URL", "redis://localhost:6379/0"),
            upload_staging_dir=os.getenv("OMNIPITCH_UPLOAD_STAGING_DIR", "./data/staging"),
            max_upload_bytes=int(os.getenv("OMNIPITCH_MAX_UPLOAD_BYTES", str(2 * 1024 * 1024 * 1024))),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()
