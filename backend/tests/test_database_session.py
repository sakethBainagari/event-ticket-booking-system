from contextlib import contextmanager
from unittest.mock import patch

import pytest
from sqlalchemy import URL, text
from sqlalchemy.orm import Session

from app import database


@pytest.mark.parametrize("request_fails", [False, True], ids=["success", "exception"])
def test_db_session_lifecycle(tmp_path, monkeypatch, request_fails):
    database_url = URL.create("sqlite", database=(tmp_path / "sessions.db").as_posix())
    monkeypatch.setenv("DATABASE_URL", str(database_url))
    engine = database.create_db_engine()
    try:
        dependency = contextmanager(database.get_db_session)
        monkeypatch.setattr(database, "engine", engine)

        def run_request():
            with dependency() as session:
                assert isinstance(session, Session)
                assert session.get_bind() is engine
                assert session.execute(text("SELECT 1")).scalar_one() == 1
                if request_fails:
                    raise RuntimeError("request failed")

        with patch.object(Session, "close", autospec=True, side_effect=Session.close) as close:
            if request_fails:
                with pytest.raises(RuntimeError, match="request failed"):
                    run_request()
            else:
                run_request()
            close.assert_called_once()
        assert engine.pool.checkedout() == 0
    finally:
        engine.dispose()
