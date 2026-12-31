from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    # Obligatorios
    DATABASE_URL: str
    SECRET_KEY: str
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str

    # API Keys
    SERPER_API_KEY: str = ""
    YOUTUBE_API_KEY: str = ""

    # Configuración
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    SCRAPER_INTERVAL_SECONDS: int = 21600
    MAX_KEYWORDS_PER_USER: int = 10
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_ALERT_TEMPLATE: str = "onmedia_alert"
    ZOHO_SMTP_HOST: str = "smtppro.zoho.com"
    ZOHO_SMTP_PORT: int = 587
    ZOHO_SMTP_USERNAME: str = ""
    ZOHO_SMTP_PASSWORD: str = ""
    ZOHO_ALERT_FROM: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()