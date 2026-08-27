"""Database session management for PayFlow Intelligence."""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Create engine (absolute path so CWD never changes the database file)
_DB_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db")
)
database_url = "sqlite:///" + _DB_FILE
engine = create_engine(database_url, echo=False)

# Create session factory
_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Get a database session."""
    db = _session_factory()
    try:
        yield db
    finally:
        db.close()
