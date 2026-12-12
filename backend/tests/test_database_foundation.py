from pathlib import Path
import subprocess
import sys

from sqlalchemy import MetaData, URL, inspect
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, create_db_engine


def test_base_maps_model_and_creates_table(tmp_path, monkeypatch):
    class Probe(Base):
        __tablename__ = "foundation_probe"
        metadata = MetaData()
        id: Mapped[int] = mapped_column(primary_key=True)

    url = URL.create("sqlite", database=(tmp_path / "mapping.db").as_posix())
    monkeypatch.setenv("DATABASE_URL", str(url))
    engine = create_db_engine()
    try:
        Probe.metadata.create_all(engine)
        assert inspect(Probe).primary_key == (Probe.__table__.c.id,)
        assert inspect(engine).has_table("foundation_probe")
        assert "foundation_probe" not in Base.metadata.tables
        with engine.connect() as first, engine.connect() as second:
            for connection in (first, second):
                assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
    finally:
        engine.dispose()


def test_alembic_upgrades_configured_database(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=(tmp_path / "migration.db").as_posix())
    monkeypatch.setenv("DATABASE_URL", str(url))
    backend = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend, check=True)

    engine = create_db_engine()
    try:
        assert inspect(engine).has_table("alembic_version")
    finally:
        engine.dispose()
