"""应用配置，从 backend/.env 读取。"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    database_url: str = "mysql+aiomysql://chatuser:chatpass@127.0.0.1:3306/deepseek_chat"
    jwt_secret: str = "change-me-in-production"
    jwt_expires_minutes: int = 10080


@lru_cache
def get_settings() -> Settings:
    return Settings()
