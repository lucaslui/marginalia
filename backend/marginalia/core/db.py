"""Postgres connections, opened the same way everywhere.

`DictRowConnection` is a `psycopg.Connection` that returns rows as dicts by default, so
nothing calling it has to remember to pass `row_factory=dict_row` itself. `create_pool`
is what long-running processes (the API, later the worker) use: connections are reused
and swapped out automatically if one drops, come back in autocommit with no prepared
statements — callers that need atomicity open `conn.transaction()` explicitly. `connect`
is a single non-pooled connection, for one-off scripts like the migration runner.
"""

from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


class DictRowConnection(psycopg.Connection[dict[str, Any]]):
    @classmethod
    def connect(cls, conninfo: str = "", **kwargs: Any) -> "DictRowConnection":
        kwargs.setdefault("row_factory", dict_row)
        return super().connect(conninfo, **kwargs)


def connect(conn_string: str, *, autocommit: bool = False) -> DictRowConnection:
    return DictRowConnection.connect(conn_string, autocommit=autocommit)


def create_pool(conn_string: str, *, max_size: int = 10) -> ConnectionPool[DictRowConnection]:
    """Pool opened and ready to use. Close with `pool.close()` (or use as a `with`)."""
    return ConnectionPool(
        conn_string,
        connection_class=DictRowConnection,
        kwargs={"autocommit": True, "prepare_threshold": 0},
        min_size=1,
        max_size=max_size,
        check=ConnectionPool.check_connection,
        open=True,
    )
