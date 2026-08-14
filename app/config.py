from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Supabase PostgreSQL is the only supported application database.
    supabase_url: str = ""
    supabase_key: str = ""  # Use anon key for client, service_role for admin
    supabase_db_url: str = Field(
        ...,
        min_length=1,
        description="PostgreSQL connection string from Supabase",
    )
    supabase_jwt_secret: str = ""

    # Use the Supabase client API directly (set to True if using supabase-py client)
    use_supabase_client: bool = False

    # JWT configuration (can use Supabase JWT secret or keep local)
    jwt_secret_key: str = "change-this-secret-key-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # Frontend
    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()