from collections import defaultdict
from datetime import datetime

import matplotlib.pyplot as plt

from services.expense_service import ExpenseService


class DashboardService:
    @staticmethod
    def monthly_summary(user_id: int, month: str) -> dict:
        items = ExpenseService.list_expenses(
            user_id,
            {"start_date": f"{month}-01", "end_date": f"{month}-31"},
        )
        total = sum(i["amount"] for i in items)

        by_category = defaultdict(float)
        by_day = defaultdict(float)
        for item in items:
            by_category[item["category"]] += item["amount"]
            by_day[item["date"]] += item["amount"]

        top_categories = sorted(by_category.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total": total,
            "top_categories": top_categories,
            "day_trend": sorted(by_day.items()),
            "count": len(items),
        }

    @staticmethod
    def build_category_chart(summary: dict):
        fig, ax = plt.subplots(figsize=(6, 4))
        labels = [x[0] for x in summary["top_categories"]] or ["No Data"]
        values = [x[1] for x in summary["top_categories"]] or [1]
        ax.pie(values, labels=labels, autopct="%1.1f%%")
        ax.set_title("Top Categories")
        return fig

    @staticmethod
    def build_day_trend_chart(summary: dict):
        fig, ax = plt.subplots(figsize=(7, 4))
        if summary["day_trend"]:
            dates = [datetime.strptime(d, "%Y-%m-%d") for d, _ in summary["day_trend"]]
            amounts = [v for _, v in summary["day_trend"]]
            ax.plot(dates, amounts, marker="o")
        ax.set_title("Daily Spend Trend")
        ax.set_xlabel("Date")
        ax.set_ylabel("Amount")
        fig.autofmt_xdate()
        return fig
