from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    DATABASE_URL: SecretStr
    REDIS_URL: str
    SECURITY_KEY: SecretStr
    ALGORITHM: str


settings = Settings()  # type: ignore
# loads from env file
