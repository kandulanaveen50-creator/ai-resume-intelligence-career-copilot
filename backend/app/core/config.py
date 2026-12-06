from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI-Powered Resume Intelligence & Career Copilot"
    app_env: str = "development"
    database_url: str = "sqlite:///./resume_copilot.db"
    max_upload_size_mb: int = 10
    max_storage_size_mb: int = Field(default=1024, gt=0)
    allowed_upload_extensions: str = ".pdf,.docx"
    upload_dir: Path = Path("./uploads")
    cors_origins: str = "http://localhost:5173"
    llm_provider: str = "none"
    llm_api_key: str = ""
    semantic_model_name: str = "all-MiniLM-L6-v2"
    semantic_model_enabled: bool = True

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_extensions(self) -> set[str]:
        return {
            extension.strip().lower()
            for extension in self.allowed_upload_extensions.split(",")
            if extension.strip()
        }

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
