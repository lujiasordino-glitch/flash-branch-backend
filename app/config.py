from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    secret_key: str = "dev-secret-key-change-in-production"
    access_token_expire_hours: int = 8
    algorithm: str = "HS256"

    feishu_app_id: str = ""
    feishu_app_secret: str = ""

    admin_username: str = "admin"
    admin_password: str = "admin123"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
