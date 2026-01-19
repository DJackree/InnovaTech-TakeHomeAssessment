from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "innova_chat"
    # Comma-separated list of allowed origins for the frontend (CORS).
    # Include both localhost and 127.0.0.1 to avoid common dev friction.
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"


settings = Settings()

