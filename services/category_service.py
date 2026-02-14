from db.database import db_cursor


class CategoryService:
    @staticmethod
    def list_categories(user_id: int) -> list[dict]:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name, monthly_budget FROM categories WHERE user_id = ? ORDER BY name",
                (user_id,),
            )
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def upsert_category(user_id: int, name: str, budget: float) -> str:
        name = (name or "").strip()
        if not name:
            return "Category name is required."
        if budget is None:
            budget = 0
        budget = float(budget)
        if budget < 0:
            return "Budget cannot be negative."

        with db_cursor() as cur:
            cur.execute(
                """
                INSERT INTO categories (user_id, name, monthly_budget)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, name) DO UPDATE SET monthly_budget = excluded.monthly_budget
                """,
                (user_id, name, budget),
            )
        return "Category saved successfully."

    @staticmethod
    def budget_alerts(user_id: int, month_prefix: str) -> list[str]:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT c.name, c.monthly_budget, COALESCE(SUM(e.amount), 0) AS spent
                FROM categories c
                LEFT JOIN expenses e
                  ON c.user_id = e.user_id
                 AND c.name = e.category
                 AND e.date LIKE ?
                WHERE c.user_id = ?
                GROUP BY c.id, c.name, c.monthly_budget
                """,
                (f"{month_prefix}%", user_id),
            )
            rows = cur.fetchall()

        alerts = []
        for row in rows:
            budget = float(row["monthly_budget"] or 0)
            spent = float(row["spent"] or 0)
            if budget > 0 and spent > budget:
                alerts.append(f"{row['name']}: spent {spent:.2f} > budget {budget:.2f}")
        return alerts
