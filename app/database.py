"""PostgreSQL owns the stock record. Each API instance has one small connection pool."""
import os

import psycopg
from psycopg_pool import ConnectionPool


class StockUnavailable(Exception):
    """The database could not complete this read."""


pool = ConnectionPool(
    kwargs=dict(host="db", user="lab", dbname="kit", password=os.environ["LAB_KEY"],
                connect_timeout=2, autocommit=True, options="-c statement_timeout=2000"),
    min_size=1, max_size=6, open=False, timeout=2,
)


def read_stock(item_id):
    try:
        with pool.connection() as conn:
            row = conn.execute("""
                SELECT e.id, e.name, sum(m.delta)
                FROM equipment e JOIN movement m ON e.id=m.equipment_id
                WHERE e.id=%s GROUP BY e.id, e.name
            """, (item_id,)).fetchone()
    except psycopg.Error as exc:
        raise StockUnavailable from exc
    if row:
        return dict(id=row[0], name=row[1], stock=row[2])
    return None
