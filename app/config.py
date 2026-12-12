from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from environment variables or a .env file."""

    database_url: str = "sqlite:///./subledger.db"
    auto_create_tables: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
