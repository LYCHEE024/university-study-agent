"""
Application configuration settings
"""
from pydantic_settings import BaseSettings
from typing import List
import os
from pathlib import Path

# Resolve backend root from this file's location
_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Application
    PROJECT_NAME: str = "University Study Agent"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Frontend URL for password reset links etc.
    FRONTEND_URL: str = "https://magic-study.cn"

    # Email Settings (Alibaba Cloud DirectMail)
    SENDER_EMAIL: str = "noreply@magic-study.cn"
    SENDER_NAME: str = "Magic Learning"
    DIRECTMAIL_REGION: str = "cn-hangzhou"

    # CORS - Updated for production deployment
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",        # Local development
        "http://localhost:3001",        # Local development alt
        "http://magic-study.cn",        # Production HTTP
        "https://magic-study.cn",       # Production HTTPS
        "http://www.magic-study.cn",    # Production with www
        "https://www.magic-study.cn"    # Production HTTPS with www
    ]

    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/university_agent"

    # Vector Database (ChromaDB) — absolute path so it works regardless of cwd
    CHROMA_PERSIST_DIRECTORY: str = str(_BACKEND_DIR / "vector-db" / "chroma")
    CHROMA_COLLECTION_NAME: str = "study_agent_embeddings"

    # File Upload — absolute paths
    UPLOAD_DIR: str = str(_BACKEND_DIR / "data" / "uploads")
    COMPREHENSIVE_LEARNING_DIR: str = str(_BACKEND_DIR / "data" / "comprehensive_learning")
    MAX_UPLOAD_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS: List[str] = [".ppt", ".pptx"]

    # LLM Settings
    DEEPSEEK_API_KEY: str = "sk-7039d9d10986457194c8f760ba70a8d6"
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_MAX_TOKENS: int = 8000
    DEEPSEEK_TEMPERATURE: float = 0.7

    # Embedding Settings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # OpenAI (optional for embeddings)
    OPENAI_API_KEY: str = ""

    # Notion Integration
    NOTION_API_TOKEN: str = ""
    NOTION_DATABASE_ID: str = ""

    # OCR Settings
    TESSERACT_PATH: str = "/usr/bin/tesseract"

    # Learning Settings
    MAX_LEARNING_POINTS_PER_WEEK: int = 10
    ANALOGY_QUESTIONS_PER_POINT: int = 3

    # Alibaba Cloud OSS
    OSS_ACCESS_KEY_ID: str = ""
    OSS_ACCESS_KEY_SECRET: str = ""
    OSS_BUCKET_NAME: str = ""
    OSS_ENDPOINT: str = ""

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = 'allow'


settings = Settings()

# Ensure required directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
os.makedirs(settings.COMPREHENSIVE_LEARNING_DIR, exist_ok=True)
