"""Runtime configuration, read from environment variables (12-factor style)."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = os.getenv("DB_PATH", "knowledge.db")
    seed_demo_data: bool = os.getenv("SEED_DEMO_DATA", "true").lower() == "true"
    s3_bucket: str | None = os.getenv("S3_BUCKET") or None
    top_k: int = int(os.getenv("TOP_K", "3"))


settings = Settings()
