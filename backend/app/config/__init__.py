import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root resolution
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Core Environment
    ROOT_DIR: Path = ROOT_DIR
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    APP_NAME: str = "Cardiology Discharge Summary Agent"
    APP_VERSION: str = "2.4.0"

    # Database
    DATABASE_URL: str = f"sqlite:///{ROOT_DIR}/data/cardio.db"

    # Storage
    STORAGE_BACKEND: str = "local"
    DOCUMENTS_STORAGE_PATH: str = str(ROOT_DIR / "data" / "documents")
    EXPORTS_STORAGE_PATH: str = str(ROOT_DIR / "data" / "exports")

    # LLM Settings
    LLM_PROVIDER: str = "anthropic"  # "anthropic" or "ollama"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # Operational Modes
    AUTH_ENABLED: bool = False
    ASYNC_PROCESSING: bool = False
    SERVE_STATIC: bool = False
    STATIC_DIR: str = str(BACKEND_DIR / "app" / "static")

    # Security & CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]


settings = Settings()

# Ensure required directories exist locally
os.makedirs(settings.DOCUMENTS_STORAGE_PATH, exist_ok=True)
os.makedirs(settings.EXPORTS_STORAGE_PATH, exist_ok=True)
os.makedirs(Path(settings.DATABASE_URL.replace("sqlite:///", "")).parent, exist_ok=True)
