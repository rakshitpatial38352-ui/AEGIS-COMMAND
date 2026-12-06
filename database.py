"""MySQL database connection management and query helpers."""

from contextlib import contextmanager
import pymysql
from pymysql.cursors import DictCursor
from config import Config


class DatabaseError(Exception):
    """Raised when a database connection or query fails."""


def get_connection(include_db: bool = True):
    """Create and return a configured PyMySQL connection."""
    params = {
        "host": Config.MYSQL_HOST,
        "port": Config.MYSQL_PORT,
        "user": Config.MYSQL_USER,
        "password": Config.MYSQL_PASSWORD,
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "connect_timeout": Config.MYSQL_CONNECT_TIMEOUT,
        "autocommit": False,
    }
    if include_db:
        params["database"] = Config.MYSQL_DB
    try:
        return pymysql.connect(**params)
    except pymysql.MySQLError as exc:
        raise DatabaseError(f"Unable to connect to MySQL database: {exc}") from exc


@contextmanager
def db_cursor(commit: bool = False):
    """Context manager yielding a PyMySQL DictCursor with automatic rollback/close."""
    conn = get_connection(include_db=True)
    cursor = conn.cursor()
    try:
        yield cursor
        if commit:
            conn.commit()
    except pymysql.IntegrityError:
        conn.rollback()
        raise
    except pymysql.MySQLError as exc:
        conn.rollback()
        raise DatabaseError(f"Database query error: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def query_all(sql: str, params=None):
    """Execute a SELECT query and return all rows as dicts."""
    with db_cursor(commit=False) as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchall()


def query_one(sql: str, params=None):
    """Execute a SELECT query and return a single row dict or None."""
    with db_cursor(commit=False) as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchone()


def execute_query(sql: str, params=None):
    """Execute an INSERT/UPDATE/DELETE query and return lastrowid and rowcount."""
    with db_cursor(commit=True) as cursor:
        rowcount = cursor.execute(sql, params or ())
        return {"lastrowid": cursor.lastrowid, "rowcount": rowcount}


def check_db_health():
    """Verify MySQL connectivity and return status tuple (ok, message)."""
    try:
        row = query_one("SELECT VERSION() AS version, DATABASE() AS db_name")
        return True, row
    except DatabaseError as exc:
        return False, str(exc)
