import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

_ROOT = Path(__file__).resolve().parents[3]  # D:\PS21

# PostgreSQL in Docker/production: set PHISHGUARD_DATABASE_URL. Default: a local SQLite file.
DATABASE_URL = os.environ.get("PHISHGUARD_DATABASE_URL") or (
    f"sqlite:///{(_ROOT / 'phishguard_dev.db').as_posix()}"
)

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_session)]