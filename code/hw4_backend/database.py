"""Database connection for DATA 260 HW4."""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = os.getenv(
    "HW4_DATABASE_URL",
    "mysql+pymysql://root@127.0.0.1:3307/s6082_rel",
)


class Base(DeclarativeBase):
    """Base class for all HW4 SQLAlchemy models."""


engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

# The assignment requires this exact variable name.
db_session_basede26 = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide one database session for a FastAPI request."""

    database = db_session_basede26()

    try:
        yield database
    finally:
        database.close()