from sqlalchemy import URL, text


def test_sqlite_engine_uses_a_database_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    from app.database import create_db_engine

    default_url = create_db_engine().url
    assert default_url.get_backend_name() == "sqlite"
    assert default_url.database not in (None, "", ":memory:", "file::memory:")
    assert default_url.query.get("mode") != "memory"

    database_file = tmp_path / "test.sqlite"
    test_url = URL.create("sqlite", database=database_file.as_posix())
    monkeypatch.setenv("DATABASE_URL", str(test_url))

    engine = create_db_engine()
    try:
        assert engine.url == test_url
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
        assert database_file.is_file()
    finally:
        engine.dispose()
