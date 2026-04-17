from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Lex Case API"
    fast_manual_review: bool = False
    app_env: str = "development"

    database_url: str
    redis_url: str
    celery_broker_url: str
    celery_result_backend: str

    scraper_mode: str = "real"
    captcha_mode: str = "mock"
    
    slack_webhook_url: str | None = None
    slack_signing_secret: str | None = None
    slack_enabled: bool = False

    
    twocaptcha_api_key: str | None = None

    tbb_search_url: str = "https://www.barobirlik.org.tr/AvukatArama"
    headless: bool = True
    playwright_timeout_ms: int = 60000

    class Config:
        env_file = ".env"


settings = Settings()