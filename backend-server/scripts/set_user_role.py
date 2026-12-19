from __future__ import annotations

import argparse

from sqlalchemy import select

from database.session import SessionLocal
from models.game_models import Role, User


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Assign a pre-defined RBAC role to an existing account."
    )
    parser.add_argument("username")
    parser.add_argument("role", choices=("player", "admin"))
    args = parser.parse_args()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == args.username))
        role = db.scalar(select(Role).where(Role.name == args.role))
        if user is None:
            parser.error(f"User {args.username!r} does not exist")
        if role is None:
            parser.error("RBAC roles are missing; run database migrations first")
        user.roles = [role]
        db.commit()
        print(f"Assigned role {role.name!r} to {user.username!r}")


if __name__ == "__main__":
    main()
