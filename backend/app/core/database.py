from typing import Generator
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import settings

is_sqlite = settings.database_url.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it cleanly after request completion."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def apply_tenant_rls_context(db: Session, organization_id: str) -> None:
    """Apply PostgreSQL Row-Level Security (RLS) session variable when connected to PostgreSQL."""
    if not is_sqlite and organization_id:
        try:
            db.execute(
                text("SET LOCAL app.current_org_id = :org_id"),
                {"org_id": str(organization_id)},
            )
        except Exception:
            pass
