"""Central application settings loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data"
    database_path: Path = PROJECT_ROOT / "data" / "supportflow.db"
    knowledge_base_path: Path = PROJECT_ROOT / "data" / "knowledge_base.md"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    log_level: str = "INFO"
    retrieval_min_score: float = Field(default=1.5, ge=0)
    retrieval_top_k: int = Field(default=3, ge=1, le=10)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    def resolve_path(value: str | Path) -> Path:
        path = Path(value)
        return path if path.is_absolute() else PROJECT_ROOT / path

    data_dir = resolve_path(os.getenv("SUPPORTFLOW_DATA_DIR", "data"))
    database_path = Path(
        resolve_path(os.getenv("SUPPORTFLOW_DB_PATH", data_dir / "supportflow.db"))
    )
    return Settings(
        data_dir=data_dir,
        database_path=database_path,
        knowledge_base_path=resolve_path(
            os.getenv("SUPPORTFLOW_KNOWLEDGE_BASE", data_dir / "knowledge_base.md")
        ),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        log_level=os.getenv("SUPPORTFLOW_LOG_LEVEL", "INFO").upper(),
        retrieval_min_score=float(os.getenv("SUPPORTFLOW_RETRIEVAL_MIN_SCORE", "1.5")),
        retrieval_top_k=int(os.getenv("SUPPORTFLOW_RETRIEVAL_TOP_K", "3")),
    )
