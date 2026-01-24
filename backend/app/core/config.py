from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Allow running the backend from either:
    # - repo root (".env")
    # - backend/ directory ("../.env")
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "innova_chat"

    # Mongo connection timeouts (milliseconds).
    # These prevent the API from hanging at startup when Mongo isn't reachable.
    mongo_server_selection_timeout_ms: int = 2000
    mongo_connect_timeout_ms: int = 2000
    mongo_socket_timeout_ms: int = 5000
    # Comma-separated list of allowed origins for the frontend (CORS).
    # Include both localhost and 127.0.0.1 to avoid common dev friction.
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # LLM configuration
    # Provider options: "gemini" (default) or "mock"
    llm_provider: str = "gemini"

    # Gemini (Google AI) configuration:
    # Docs: https://ai.google.dev/gemini-api/docs
    gemini_api_key: str | None = None
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_model: str = "gemini-2.5-flash"
    gemini_max_output_tokens: int = 4096


settings = Settings()

