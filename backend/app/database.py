import os
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session


def create_db_engine() -> Engine:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./events.db")
    return create_engine(database_url)


engine = create_db_engine()


def get_db_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
