from datetime import datetime


VALID_RECURRING = {"none", "weekly", "monthly"}


def validate_username(username: str) -> str:
    username = (username or "").strip()
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    return username


def validate_password(password: str) -> str:
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    return password


def validate_date(date_text: str) -> str:
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Date must be in YYYY-MM-DD format.") from exc
    return date_text


def validate_amount(amount) -> float:
    try:
        value = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValueError("Amount must be a valid number.") from exc
    if value <= 0:
        raise ValueError("Amount must be greater than 0.")
    return value


def validate_recurring_frequency(freq: str) -> str:
    freq = (freq or "none").strip().lower()
    if freq not in VALID_RECURRING:
        raise ValueError("Recurring must be one of: none, weekly, monthly.")
    return freq


def parse_tags(tags: str) -> str:
    if not tags:
        return ""
    cleaned = [tag.strip() for tag in tags.split(",") if tag.strip()]
    return ",".join(cleaned)
