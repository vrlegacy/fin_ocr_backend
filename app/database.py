from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings


def normalize_database_url(url: str) -> str:
    """Pin Postgres URLs to the psycopg2 driver.

    SQLAlchemy 2.1 made psycopg (v3) the default driver for plain
    "postgresql://" URLs, but this app ships psycopg2-binary. Supabase and
    Render hand out plain "postgresql://" / "postgres://" URLs, so name the
    driver explicitly instead of relying on the library default.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


DATABASE_URL = normalize_database_url(settings.DATABASE_URL)

connect_args = {}
engine_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    # For SQLite, check_same_thread needs to be False for FastAPI concurrent requests
    connect_args = {"check_same_thread": False}
else:
    # Fail fast instead of hanging startup when the database is unreachable,
    # and drop pooled connections the Supabase pooler has already closed.
    connect_args = {"connect_timeout": 10}
    engine_kwargs = {"pool_pre_ping": True}

engine = create_engine(DATABASE_URL, connect_args=connect_args, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
