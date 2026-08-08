"""SQLAlchemy database session and initialization."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker, declarative_base
from contextlib import contextmanager
from typing import Generator

# Declarative base for all models
Base = declarative_base()

# Session factory (will be initialized with engine)
SessionLocal = None


def init_db(database_url: str):
    """Initialize database engine and create tables."""
    engine = create_engine(
        database_url,
        echo=False,
        connect_args={"check_same_thread": False},  # For SQLite
    )

    # Enable foreign keys and WAL mode for high performance SQLite on Windows
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    # Create all tables
    Base.metadata.create_all(engine)

    # Auto-migration for missing columns in existing tables
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA table_info(firms)"))
            columns = [row[1] for row in result.fetchall()]
            if "website" not in columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN website VARCHAR(255)"))
            if "hr_contact" not in columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN hr_contact VARCHAR(100)"))
            if "accounts_contact" not in columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN accounts_contact VARCHAR(100)"))
            conn.commit()
    except Exception as e:
        pass

    # Initialize session factory
    global SessionLocal
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    return engine


def get_session() -> Session:
    """Get a new database session."""
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return SessionLocal()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope for database operations."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
