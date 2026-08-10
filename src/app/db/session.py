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
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

    # CRITICAL: Import models so Base.metadata is populated before create_all!
    import app.models  # noqa: F401

    # Create all tables
    Base.metadata.create_all(engine)

    # Auto-migration for missing columns in existing tables
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            # Check firms table
            result = conn.execute(text("PRAGMA table_info(firms)"))
            firm_columns = [row[1] for row in result.fetchall()]
            if "website" not in firm_columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN website VARCHAR(255)"))
            if "hr_contact" not in firm_columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN hr_contact VARCHAR(100)"))
            if "accounts_contact" not in firm_columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN accounts_contact VARCHAR(100)"))
            if "bank_details" not in firm_columns:
                conn.execute(text("ALTER TABLE firms ADD COLUMN bank_details JSON"))

            # Check employees table
            result = conn.execute(text("PRAGMA table_info(employees)"))
            emp_columns = [row[1] for row in result.fetchall()]
            if "tax_regime" not in emp_columns:
                conn.execute(text("ALTER TABLE employees ADD COLUMN tax_regime VARCHAR(20) DEFAULT 'Old'"))
            if "bank_name" not in emp_columns:
                conn.execute(text("ALTER TABLE employees ADD COLUMN bank_name VARCHAR(255)"))
            if "account_number" not in emp_columns:
                conn.execute(text("ALTER TABLE employees ADD COLUMN account_number VARCHAR(50)"))
            if "ifsc_code" not in emp_columns:
                conn.execute(text("ALTER TABLE employees ADD COLUMN ifsc_code VARCHAR(20)"))
            if "account_holder_name" not in emp_columns:
                conn.execute(text("ALTER TABLE employees ADD COLUMN account_holder_name VARCHAR(255)"))

            # Check payslip_generations table
            result = conn.execute(text("PRAGMA table_info(payslip_generations)"))
            pg_columns = [row[1] for row in result.fetchall()]
            for col_name in ["previous_advance", "current_advance", "advance_deduction", "advance_balance"]:
                if col_name not in pg_columns:
                    conn.execute(text(f"ALTER TABLE payslip_generations ADD COLUMN {col_name} NUMERIC(12, 2) DEFAULT 0"))

            for col_name in ["total_working_days", "days_worked"]:
                if col_name not in pg_columns:
                    conn.execute(text(f"ALTER TABLE payslip_generations ADD COLUMN {col_name} VARCHAR(20)"))

            conn.commit()
    except Exception as e:
        pass

    # Initialize session factory
    global SessionLocal
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)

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
