"""
app/db/session.py — SQLAlchemy engine, session factory, and DB dependency.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker


_backend_env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_backend_env_path)
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Create backend/.env and paste your PostgreSQL connection string there."
    )

_connect_args: dict[str, str] = {}
if DATABASE_URL.startswith("postgresql"):
    _connect_args["sslmode"] = "require"

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_timeout=15,
    future=True,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ping_database(retries: int = 3, delay_seconds: float = 0.5) -> tuple[bool, str | None]:
    """Probe the database connection with retries and return a simple status tuple."""
    last_error: str | None = None

    for attempt in range(1, retries + 1):
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
            return True, None
        except SQLAlchemyError as exc:
            last_error = str(exc)
            if attempt < retries:
                time.sleep(delay_seconds * attempt)

    return False, last_error


def get_db():
    """FastAPI dependency: yields a DB session and ensures it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
