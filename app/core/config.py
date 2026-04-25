from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Personal Finance Coach"
    environment: str = "dev"
    database_url: str = "sqlite:///./finance_coach.db"
    secret_key: str = "change-me-super-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    enable_scheduler: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
