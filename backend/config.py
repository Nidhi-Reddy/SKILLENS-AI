import os
from pydantic import BaseModel

# Absolute paths so the app behaves identically no matter which folder you start it from.
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _sqlite_url() -> str:
    return "sqlite:///" + os.path.join(ROOT_DIR, "skill_lens.db").replace("\\", "/")


class Settings(BaseModel):
    PROJECT_NAME: str = "SkillLens"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api"
    DATABASE_URL: str = os.getenv("DATABASE_URL", _sqlite_url())
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", os.path.join(ROOT_DIR, "storage"))
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", os.path.join(ROOT_DIR, "storage", "uploads"))
    SECRET_KEY: str = os.getenv("SKILLLENS_SECRET", "change-me-in-production-skilllens-2026")
    TOKEN_TTL_HOURS: int = int(os.getenv("SKILLLENS_TOKEN_TTL_HOURS", "168"))
    MAX_UPLOAD_MB: int = 8


settings = Settings()

os.makedirs(settings.STORAGE_DIR, exist_ok=True)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
