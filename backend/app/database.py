"""
Database engine + session management.

Reads DATABASE_URL from environment. Defaults to local SQLite for zero-setup
local development; production (docker-compose / ECS) sets DATABASE_URL to the
Postgres connection string.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./local_dev.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Called on startup for local/demo use.
    For production, use Alembic migrations instead (see docs/DEPLOYMENT.md)."""
    from app.models.database import Base
    Base.metadata.create_all(bind=engine)
