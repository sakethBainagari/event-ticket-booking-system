import os

from sqlalchemy import Engine, create_engine


def create_db_engine() -> Engine:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./events.db")
    return create_engine(database_url)
