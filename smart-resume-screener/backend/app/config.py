import os
from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"

DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)


class Settings(BaseSettings):
    APP_NAME: str = "Smart Resume Screener"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'resume_screener.db'}"
    
    # Gemini AI Config
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    # Default model as per latest Gemini recommendations
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
    
    # Scoring Weights & Thresholds
    STRONG_FIT_THRESHOLD: float = 8.0
    MODERATE_FIT_THRESHOLD: float = 5.0
    
    # Upload limits (bytes)
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: list[str] = [".pdf", ".txt", ".md", ".docx"]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
