from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://chat_user:chat_password@localhost:5432/chat_db"

    # Redis (KV_URL is set by Vercel Upstash marketplace integration)
    REDIS_URL: str = "redis://localhost:6379/0"
    KV_URL: str | None = None

    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # App
    ENVIRONMENT: str = "development"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @model_validator(mode="after")
    def prefer_marketplace_redis_url(self):
        if self.KV_URL and (
            not self.REDIS_URL or self.REDIS_URL.startswith("redis://localhost")
        ):
            self.REDIS_URL = self.KV_URL
        return self


settings = Settings()

