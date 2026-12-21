#!/usr/bin/env python3
"""Look after your data from the terminal. Run through make:

  make backup                 back up the database now
  make backups                list backups
  make restore                put the newest backup back (stop the app first)
  make restore FILE=<name>    put a specific backup back
  make export                 write everything to twcm-export.zip in this folder
  make password               set or change the password (needed before using a phone)
  make password-off           remove the password
"""
import getpass
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import auth, safety  # noqa: E402
from backend.config import get_settings  # noqa: E402
from backend.db import connect  # noqa: E402
from backend.export import build_export  # noqa: E402


def main(argv: list[str]) -> int:
    settings = get_settings()
    command = argv[0] if argv else "list"
    if command == "backup":
        path = safety.create_backup(settings.db_path, settings.backups_dir, "manual")
        print(f"Saved {path}")
    elif command == "list":
        found = safety.list_backups(settings.backups_dir)
        if not found:
            print("No backups yet. Make one with: make backup")
        for item in found:
            print(f"{item['name']}  {item['size'] // 1024} KB  {item['created']}")
    elif command == "restore":
        name = argv[1] if len(argv) > 1 and argv[1] else None
        try:
            chosen = safety.restore(settings.db_path, settings.backups_dir, name)
        except (FileNotFoundError, safety.DatabaseDamaged) as exc:
            print(exc)
            return 1
        print(f"Restored {chosen.name}. Start the app again with: make run")
    elif command == "export":
        conn = connect(settings.db_path)
        try:
            temp = build_export(conn)
        finally:
            conn.close()
        shutil.move(str(temp), "twcm-export.zip")
        print("Wrote twcm-export.zip")
    elif command == "password":
        first = getpass.getpass("New password (at least 8 characters): ")
        if first != getpass.getpass("Type it again: "):
            print("The two did not match. Nothing was changed.")
            return 1
        try:
            auth.set_password(first)
        except ValueError as exc:
            print(exc)
            return 1
        print("Password set. Everyone is signed out. No restart is needed.")
    elif command == "password-off":
        auth.remove_password()
        print("Password removed. Anyone who can reach the app can open it.")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
