import getpass
import sys

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import database
from app.auth import Registration, create_user


def main() -> int:
    try:
        data = Registration(
            name=input("Name: "),
            email=input("Email: "),
            password=getpass.getpass("Password: "),
        )
        with Session(database.engine) as session:
            create_user(data, session, role="admin")
    except ValidationError as error:
        for item in error.errors(include_input=False):
            print(f"{item['loc'][0]}: {item['msg']}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Database operation failed. Check DATABASE_URL and migrations.", file=sys.stderr)
        return 1
    print("Administrator created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
