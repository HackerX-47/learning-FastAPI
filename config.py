# config.py is used to keep application-wide configuration in one place
# Suppose your application needs:
# - Database URL
# - JWT secret key
# - JWT algorithm
# - Token expiration time
# - Other environment-specific settings
# Instead of writing these values in multiple files, you centralize them in config.py.

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR/".env",
        env_file_encoding="utf-8",
    )

    database_url: str

    secret_key: SecretStr
    algorithm:  str = "HS256"
    access_token_expire_minutes: int = 30

    max_upload_size_bytes: int = 5 * 1024 * 1024
    posts_per_page: int = 10
    reset_token_expire_minutes: int = 60


    # Email provider selection
    email_provider: str = "smtp"

    # SMTP configuration (Mailtrap Sandbox)
    mail_server: str = "localhost"
    mail_port: int = 587
    mail_username: str = ""
    mail_password: SecretStr = SecretStr("")
    mail_from: str = "noreply@example.com"
    mail_use_tls: bool = True

    # Brevo HTTP API configuration
    brevo_api_key: SecretStr = SecretStr("")

    frontend_url: str = "http://localhost:8000"

    # S3 Configuration
    s3_bucket_name: str
    s3_region: str = "us-east-1"
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    s3_endpoint_url: str | None = None


settings = Settings()  # type: ignore[call-arg] # Loaded from .env file