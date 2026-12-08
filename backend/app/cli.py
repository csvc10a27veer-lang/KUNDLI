"""Administrative CLI for creating staff/admin accounts securely without hardcoded credentials."""

import argparse
import asyncio
from datetime import datetime, timezone
import getpass
import sys

from app.config import get_settings
from app.db import close_db, connect_db
from app.models.auth import CreateUserRequest
from app.services.auth_service import hash_password


async def _create_user(args: argparse.Namespace) -> int:
    password = args.password or getpass.getpass("Password (min 10 chars): ")
    confirm = args.password or getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Error: Passwords do not match.", file=sys.stderr)
        return 1

    req = CreateUserRequest(
        username=args.username,
        email=args.email,
        full_name=args.full_name,
        password=password,
        role=args.role,
    )

    cfg = get_settings()
    db = await connect_db(cfg)
    try:
        existing = await db["users"].find_one(
            {"$or": [{"username": req.username}, {"email": req.email.lower()}]}
        )
        if existing:
            print("Error: A user with that username or email already exists.", file=sys.stderr)
            return 1

        now = datetime.now(timezone.utc)
        await db["users"].insert_one(
            {
                "username": req.username,
                "email": req.email.lower(),
                "full_name": req.full_name,
                "role": req.role,
                "password_hash": hash_password(req.password),
                "is_active": True,
                "last_login_at": None,
                "created_at": now,
                "updated_at": now,
            }
        )
        print(f"Created {req.role} user '{req.username}' ({req.email.lower()}).")
        return 0
    finally:
        await close_db()


def main() -> None:
    parser = argparse.ArgumentParser(description="VJSP Staff Account Management CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    cu = sub.add_parser("create-user", help="Create a staff or admin account with Argon2 hash")
    cu.add_argument("--username", required=True)
    cu.add_argument("--email", required=True)
    cu.add_argument("--full-name", required=True)
    cu.add_argument("--role", choices=["admin", "staff"], default="staff")
    cu.add_argument("--password", default=None, help="Optional; if omitted, prompts interactively")

    args = parser.parse_args()
    if args.command == "create-user":
        raise SystemExit(asyncio.run(_create_user(args)))


if __name__ == "__main__":
    main()
