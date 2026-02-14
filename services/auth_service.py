from db.database import cleanup_expired_sessions, db_cursor
from utils.security import (
    generate_session_token,
    hash_password,
    session_expiry_iso,
    utc_now_iso,
    verify_password,
)
from utils.validation import validate_password, validate_username


class AuthService:
    @staticmethod
    def register(username: str, password: str) -> str:
        username = validate_username(username)
        password = validate_password(password)
        pw_hash = hash_password(password)

        try:
            with db_cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                    (username, pw_hash, utc_now_iso()),
                )
                cur.execute(
                    "INSERT INTO categories (user_id, name, monthly_budget) VALUES ((SELECT id FROM users WHERE username = ?), ?, ?)",
                    (username, "General", 0),
                )
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                return "Username already exists."
            return f"Registration failed: {exc}"

        return "Registration successful. Please log in."

    @staticmethod
    def login(username: str, password: str) -> tuple[bool, str]:
        cleanup_expired_sessions()
        with db_cursor() as cur:
            cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
            row = cur.fetchone()
            if not row or not verify_password(password, row["password_hash"]):
                return False, "Invalid username or password."

            token = generate_session_token()
            cur.execute(
                "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token, row["id"], utc_now_iso(), session_expiry_iso()),
            )
        return True, token

    @staticmethod
    def logout(token: str) -> None:
        with db_cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE token = ?", (token,))

    @staticmethod
    def get_user_id_from_session(token: str) -> int | None:
        if not token:
            return None
        cleanup_expired_sessions()
        with db_cursor() as cur:
            cur.execute(
                "SELECT user_id FROM sessions WHERE token = ?",
                (token,),
            )
            row = cur.fetchone()
            return row["user_id"] if row else None
