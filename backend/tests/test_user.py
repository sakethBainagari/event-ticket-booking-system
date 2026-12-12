import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_user_constraints_and_defaults(tmp_path):
    from app.models import User

    engine = create_engine(f"sqlite:///{tmp_path.as_posix()}/users.db")
    User.__table__.create(engine)
    values = dict(name="Asha", email="asha@example.com", password_hash="hash")
    with Session(engine) as session:
        user = User(**values)
        session.add(user)
        session.commit()
        assert user.id and user.created_at and user.role == "user"
        for overrides in ({}, {"email": "other@example.com", "role": "owner"}):
            session.add(User(**(values | overrides)))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
    columns = inspect(engine).get_columns("users")
    assert all(not column["nullable"] for column in columns)
    engine.dispose()
