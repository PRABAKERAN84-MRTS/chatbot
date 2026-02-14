import csv
import shutil
from pathlib import Path

from db.database import DB_PATH
from services.expense_service import ExpenseService


class ImportExportService:
    @staticmethod
    def export_csv(user_id: int, start_date: str, end_date: str, output_path: str) -> str:
        items = ExpenseService.list_expenses(
            user_id,
            {"start_date": start_date, "end_date": end_date},
        )
        if not items:
            raise ValueError("No expenses found for selected range.")

        fields = [
            "id",
            "date",
            "amount",
            "category",
            "payment_method",
            "notes",
            "vendor",
            "tags",
            "recurring_frequency",
            "next_due_date",
        ]
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for item in items:
                writer.writerow({k: item.get(k, "") for k in fields})

        return output_path

    @staticmethod
    def import_csv(user_id: int, csv_path: str, mapping_text: str) -> str:
        if not csv_path:
            return "Please upload a CSV file."

        mapping = {}
        for pair in (mapping_text or "").split(","):
            if ":" in pair:
                k, v = pair.split(":", 1)
                mapping[k.strip()] = v.strip()

        required = ["date", "amount", "category", "payment_method"]
        for req in required:
            if req not in mapping:
                return "Mapping must include date, amount, category, payment_method."

        count = 0
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                payload = {
                    "date": row.get(mapping["date"], ""),
                    "amount": row.get(mapping["amount"], ""),
                    "category": row.get(mapping["category"], "General"),
                    "payment_method": row.get(mapping["payment_method"], "cash"),
                    "notes": row.get(mapping.get("notes", ""), ""),
                    "vendor": row.get(mapping.get("vendor", ""), ""),
                    "tags": row.get(mapping.get("tags", ""), ""),
                    "recurring_frequency": row.get(mapping.get("recurring_frequency", ""), "none"),
                }
                ExpenseService.add_expense(user_id, payload)
                count += 1

        return f"Imported {count} expenses successfully."

    @staticmethod
    def backup_db(output_path: str) -> str:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(DB_PATH, output_path)
        return output_path

    @staticmethod
    def restore_db(backup_file_path: str) -> str:
        if not backup_file_path:
            return "Please upload a backup file."
        shutil.copy2(backup_file_path, DB_PATH)
        return "Database restored successfully. Please refresh the app."
