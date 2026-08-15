from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


# Supabase PostgreSQL is mandatory; never silently fall back to a local database.
DATABASE_URL = settings.supabase_db_url

# Clean possible whitespace / accidental surrounding quotes from environment variables.
if DATABASE_URL:
    DATABASE_URL = DATABASE_URL.strip().strip('"').strip("'")

if not DATABASE_URL:
    raise ValueError("SUPABASE_DB_URL is required and cannot be empty.")

# Normalize legacy PostgreSQL URL format.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql://",
        1,
    )

# Validate the connection string using SQLAlchemy instead of only startswith().
try:
    parsed_url = make_url(DATABASE_URL)
except Exception as exc:
    raise ValueError(
        "SUPABASE_DB_URL is not a valid database connection string."
    ) from exc

if parsed_url.get_backend_name() != "postgresql":
    raise ValueError(
        "SUPABASE_DB_URL must be a PostgreSQL connection string."
    )


engine = create_engine(
    DATABASE_URL,
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Optional: Supabase client for direct Supabase operations (auth, storage, etc.)
def get_supabase_client():
    """Get Supabase client if configured."""
    if settings.supabase_url and settings.supabase_key:
        from supabase import create_client, Client

        return create_client(
            settings.supabase_url,
            settings.supabase_key,
        )

    return None


# Alias kept for backwards compatibility
def connect_db():
    """Legacy alias for get_db dependency."""
    return get_db()