from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # Database
    database_url: str

    # Authentication
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    frontend_base_url: str = "http://localhost:3000"
    google_client_id: str

    # Cloudflare Turnstile CAPTCHA
    turnstile_secret_key: str | None = None

    # Xendit Payment Sessions
    # Keep these optional so the API can still start before Xendit is configured.
    xendit_secret_key: str | None = None
    xendit_callback_token: str | None = None
    xendit_api_url: str = "https://api.xendit.co"
    xendit_success_return_url: str | None = None
    xendit_cancel_return_url: str | None = None

    # Supabase Storage
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_profile_bucket: str = "profile-pictures"
    supabase_portfolio_bucket: str = "portfolio-files"
    supabase_contract_attachments_bucket: str = "contract-attachments"

    # Google SMTP Email Notifications
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "GigWiser"
    smtp_use_tls: bool = True

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()