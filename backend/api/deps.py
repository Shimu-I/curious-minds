import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends

from backend.config import get_settings
from backend.db import connect


def get_conn() -> Iterator[sqlite3.Connection]:
    conn = connect(get_settings().db_path)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
