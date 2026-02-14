from datetime import datetime, timedelta

from db.database import db_cursor
from utils.security import utc_now_iso
from utils.validation import (
    parse_tags,
    validate_amount,
    validate_date,
    validate_recurring_frequency,
)


class ExpenseService:
    @staticmethod
    def _next_due(date_text: str, freq: str) -> str | None:
        if freq == "none":
            return None
        current = datetime.strptime(date_text, "%Y-%m-%d")
        if freq == "weekly":
            return (current + timedelta(days=7)).strftime("%Y-%m-%d")
        if freq == "monthly":
            next_month = current.month + 1
            year = current.year + (1 if next_month > 12 else 0)
            month = 1 if next_month > 12 else next_month
            day = min(current.day, 28)
            return datetime(year, month, day).strftime("%Y-%m-%d")
        return None

    @staticmethod
    def add_expense(user_id: int, payload: dict) -> str:
        date_text = validate_date(payload.get("date", ""))
        amount = validate_amount(payload.get("amount"))
        recurring = validate_recurring_frequency(payload.get("recurring_frequency"))
        next_due = ExpenseService._next_due(date_text, recurring)

        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO expenses (
                    user_id, date, amount, category, payment_method, notes, vendor,
                    tags, recurring_frequency, next_due_date, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    date_text,
                    amount,
                    (payload.get("category") or "General").strip(),
                    (payload.get("payment_method") or "cash").strip(),
                    (payload.get("notes") or "").strip(),
                    (payload.get("vendor") or "").strip(),
                    parse_tags(payload.get("tags", "")),
                    recurring,
                    next_due,
                    utc_now_iso(),
                    utc_now_iso(),
                ),
            )
        return "Expense added successfully."

    @staticmethod
    def list_expenses(user_id: int, filters: dict | None = None) -> list[dict]:
        filters = filters or {}
        query = "SELECT * FROM expenses WHERE user_id = ?"
        params = [user_id]

        if filters.get("start_date"):
            query += " AND date >= ?"
            params.append(filters["start_date"])
        if filters.get("end_date"):
            query += " AND date <= ?"
            params.append(filters["end_date"])
        for key in ["category", "vendor", "payment_method"]:
            if filters.get(key):
                query += f" AND {key} = ?"
                params.append(filters[key])

        query += " ORDER BY date DESC, id DESC"

        with db_cursor() as cur:
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def update_expense(user_id: int, expense_id: int, payload: dict) -> str:
        date_text = validate_date(payload.get("date", ""))
        amount = validate_amount(payload.get("amount"))
        recurring = validate_recurring_frequency(payload.get("recurring_frequency"))
        next_due = ExpenseService._next_due(date_text, recurring)

        with db_cursor() as cur:
            cur.execute(
                """
                UPDATE expenses
                SET date = ?, amount = ?, category = ?, payment_method = ?,
                    notes = ?, vendor = ?, tags = ?, recurring_frequency = ?,
                    next_due_date = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    date_text,
                    amount,
                    payload.get("category", "General"),
                    payload.get("payment_method", "cash"),
                    payload.get("notes", ""),
                    payload.get("vendor", ""),
                    parse_tags(payload.get("tags", "")),
                    recurring,
                    next_due,
                    utc_now_iso(),
                    expense_id,
                    user_id,
                ),
            )
            if cur.rowcount == 0:
                return "Expense not found."
        return "Expense updated successfully."

    @staticmethod
    def delete_expense(user_id: int, expense_id: int) -> str:
        with db_cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", (expense_id, user_id))
            if cur.rowcount == 0:
                return "Expense not found."
        return "Expense deleted successfully."

    @staticmethod
    def generate_due_recurring_expenses(user_id: int, as_of_date: str) -> str:
        validate_date(as_of_date)
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT * FROM expenses
                WHERE user_id = ?
                  AND recurring_frequency IN ('weekly', 'monthly')
                  AND next_due_date IS NOT NULL
                  AND next_due_date <= ?
                """,
                (user_id, as_of_date),
            )
            due_rows = [dict(r) for r in cur.fetchall()]

        created = 0
        for row in due_rows:
            payload = {
                "date": row["next_due_date"],
                "amount": row["amount"],
                "category": row["category"],
                "payment_method": row["payment_method"],
                "notes": row["notes"],
                "vendor": row["vendor"],
                "tags": row["tags"],
                "recurring_frequency": row["recurring_frequency"],
            }
            ExpenseService.add_expense(user_id, payload)
            created += 1

        return f"Generated {created} recurring expense(s)."
