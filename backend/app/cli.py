"""Command-line tools.

Create the first administrator (public registration can only make regular users):

    python -m app.cli create-admin --name "Site Admin" --email admin@example.com
"""

import argparse
import getpass
import sys
from collections.abc import Sequence

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.init_db import init_db
from app.db.session import get_engine
from app.models.user import UserRole
from app.schemas.user import UserCreate
from app.services.auth_service import EmailAlreadyRegisteredError, register_user


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="create an administrator account")
    admin.add_argument("--name", required=True)
    admin.add_argument("--email", required=True)
    admin.add_argument("--password", help="omit to be prompted without echo")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    password = args.password or getpass.getpass("Password: ")

    try:
        data = UserCreate(name=args.name, email=args.email, password=password)
    except ValidationError as error:
        for problem in error.errors():
            field = ".".join(str(part) for part in problem["loc"])
            print(f"Invalid {field}: {problem['msg']}", file=sys.stderr)
        return 1

    engine = get_engine()
    init_db(engine)
    with Session(engine) as db:
        try:
            user = register_user(db, data, role=UserRole.ADMIN)
        except EmailAlreadyRegisteredError:
            print(f"Email already registered: {data.email}", file=sys.stderr)
            return 1
        print(f"Created admin {user.email}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
