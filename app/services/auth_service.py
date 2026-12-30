
from functools import wraps

from flask import (
    session,
    redirect,
    url_for,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from db import fetch_one, get_connection


# ==========================================
# CURRENT USER
# ==========================================

def get_current_user():

    user_id = session.get("user_id")

    if not user_id:
        return None

    return fetch_one(
        """
        SELECT id, username, email, created_at
        FROM users
        WHERE id = %s
        """,
        (user_id,)
    )


# ==========================================
# REGISTER USER
# ==========================================

def register_user(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3:
        raise ValueError(
            "Username must contain at least 3 characters."
        )

    if len(username) > 80:
        raise ValueError("Username is too long.")

    if len(email) > 255 or "@" not in email:
        raise ValueError("Enter a valid email address.")

    if len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    existing = fetch_one(
        "SELECT id FROM users WHERE email = %s",
        (email,)
    )

    if existing:
        raise ValueError(
            "An account with this email already exists."
        )

    password_hash = generate_password_hash(password)

    with get_connection() as conn:

        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO users (
                    username,
                    email,
                    password_hash
                )

                VALUES (%s, %s, %s)

                RETURNING id
                """,
                (username, email, password_hash)
            )

            user = cur.fetchone()

            return user["id"]


# ==========================================
# LOGIN USER
# ==========================================

def authenticate_user(email, password):

    email = email.strip().lower()

    user = fetch_one(
        """
        SELECT *
        FROM users
        WHERE email = %s
        """,
        (email,)
    )

    if not user:
        return None

    if not check_password_hash(
        user["password_hash"],
        password
    ):
        return None

    return user


# ==========================================
# LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if not session.get("user_id"):

            flash("Please login to continue.", "warning")

            return redirect(
                url_for("auth.login")
            )

        return view(*args, **kwargs)

    return wrapped_view


# ==========================================
# TOURNAMENT OWNERSHIP
# ==========================================

def get_owned_tournament(tournament_id):

    user_id = session.get("user_id")

    if not user_id:
        return None

    return fetch_one(
        """
        SELECT *
        FROM tournaments
        WHERE id = %s
        AND user_id = %s
        """,
        (tournament_id, user_id)
    )

# ==========================================
# TOURNAMENT VISIBILITY
# ==========================================

def get_visible_tournament(tournament_id):
    """
    Return a tournament to any authenticated user.

    This function is intended only for read-only pages.
    It must not be used by upload, edit, delete or other
    tournament-management routes.
    """

    user_id = session.get("user_id")

    if not user_id:
        return None

    return fetch_one(
        """
        SELECT
            t.*,
            u.username AS owner_name
        FROM tournaments t
        JOIN users u ON u.id = t.user_id
        WHERE t.id = %s
        """,
        (tournament_id,)
    )