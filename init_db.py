"""Database initialization script: creates schema and seeds sample intelligence data."""

import os
import sys
import pymysql
from werkzeug.security import generate_password_hash
from config import Config


def initialize_database():
    """Execute database/schema.sql and verify the default admin user."""
    schema_path = os.path.join(os.path.dirname(__file__), "database", "schema.sql")
    if not os.path.exists(schema_path):
        print(f"ERROR: Schema file not found at {schema_path}")
        sys.exit(1)

    with open(schema_path, "r", encoding="utf-8") as f:
        sql_content = f.read()

    # Connect without specifying DB first so CREATE DATABASE runs cleanly
    conn = pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )

    try:
        with conn.cursor() as cursor:
            statements = []
            current = []
            for line in sql_content.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("--"):
                    continue
                current.append(line)
                if stripped.endswith(";"):
                    stmt = "\n".join(current).strip().rstrip(";")
                    if stmt:
                        statements.append(stmt)
                    current = []

            for stmt in statements:
                cursor.execute(stmt)

            # Ensure configured default admin exists with up-to-date hash
            cursor.execute(f"USE `{Config.MYSQL_DB}`")
            cursor.execute("SELECT user_id FROM admin_users WHERE username = %s", (Config.DEFAULT_ADMIN_USER,))
            if not cursor.fetchone():
                pw_hash = generate_password_hash(Config.DEFAULT_ADMIN_PASS, method="pbkdf2:sha256")
                cursor.execute(
                    "INSERT INTO admin_users (username, full_name, role, password_hash) VALUES (%s, %s, %s, %s)",
                    (Config.DEFAULT_ADMIN_USER, "Evelyn Vance", "Director of Clandestine Operations", pw_hash),
                )

        print(f"SUCCESS: Database '{Config.MYSQL_DB}' initialized and seeded.")
    finally:
        conn.close()


if __name__ == "__main__":
    initialize_database()
