import os
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


def _enable_foreign_keys(connection, _connection_record):
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def create_db_engine() -> Engine:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./events.db")
    db_engine = create_engine(database_url)
    if db_engine.dialect.name == "sqlite":
        event.listen(db_engine, "connect", _enable_foreign_keys)
    return db_engine


engine = create_db_engine()


def get_db_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
