import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    app_name: str = "Agente IA RIF"
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://rif:rif@localhost:5432/rif")
    output_dir: Path = Path(os.getenv("OUTPUT_DIR", str(PROJECT_ROOT / "outputs")))
    upload_dir: Path = Path(os.getenv("UPLOAD_DIR", str(PROJECT_ROOT / "uploads")))
    enable_db_write: bool = os.getenv("ENABLE_DB_WRITE", "false").lower() in {"1", "true", "yes", "sim"}
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:8b")


@lru_cache
def get_settings() -> Settings:
    return Settings()
