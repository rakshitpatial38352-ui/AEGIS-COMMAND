"""Admin authentication model."""

from werkzeug.security import check_password_hash
from database import query_one, execute_query
from models import serialize_row


def authenticate_admin(username: str, password: str):
    """Verify username and password hash; return admin dict on success or None."""
    if not username or not password:
        return None
    user = query_one(
        """
        SELECT user_id, username, full_name, role, password_hash, last_login
        FROM admin_users
        WHERE username = %s
        """,
        (username.strip(),),
    )
    if not user:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None

    execute_query(
        "UPDATE admin_users SET last_login = NOW() WHERE user_id = %s",
        (user["user_id"],),
    )
    user.pop("password_hash", None)
    return serialize_row(user)


def get_admin_by_id(user_id: int):
    """Fetch sanitized admin profile."""
    row = query_one(
        "SELECT user_id, username, full_name, role, last_login FROM admin_users WHERE user_id = %s",
        (user_id,),
    )
    return serialize_row(row) if row else None
