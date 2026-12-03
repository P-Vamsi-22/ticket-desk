import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Overridable so the Playwright run can use its own e2e.db (research R7).
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./ticket.db")

# SQLite (local dev, tests) needs check_same_thread=False; Postgres (Docker Compose) needs nothing extra.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
