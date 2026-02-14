from datetime import date
from pathlib import Path

import gradio as gr
import pandas as pd

from db.database import initialize_db
from services.auth_service import AuthService
from services.category_service import CategoryService
from services.dashboard_service import DashboardService
from services.expense_service import ExpenseService
from services.import_export_service import ImportExportService


initialize_db()


def _require_auth(token: str) -> tuple[int | None, str | None]:
    user_id = AuthService.get_user_id_from_session(token)
    if not user_id:
        return None, "Please log in first."
    return user_id, None


def _expenses_dataframe(expenses: list[dict]) -> pd.DataFrame:
    if not expenses:
        return pd.DataFrame(
            columns=["id", "date", "amount", "category", "payment_method", "vendor", "tags", "recurring_frequency"]
        )
    return pd.DataFrame(expenses)[
        ["id", "date", "amount", "category", "payment_method", "vendor", "tags", "recurring_frequency"]
    ]


def create_app() -> gr.Blocks:
    with gr.Blocks(title="Expense Manager") as demo:
        session_token = gr.State("")

        gr.Markdown("# Expense Manager (Gradio + SQLite)")
        with gr.Tab("Authentication"):
            with gr.Row():
                reg_username = gr.Textbox(label="Register Username")
                reg_password = gr.Textbox(label="Register Password", type="password")
                reg_btn = gr.Button("Register")
            reg_msg = gr.Markdown()

            with gr.Row():
                log_username = gr.Textbox(label="Login Username")
                log_password = gr.Textbox(label="Login Password", type="password")
                log_btn = gr.Button("Login")
                logout_btn = gr.Button("Logout")
            log_msg = gr.Markdown()

        with gr.Tab("Expenses"):
            with gr.Row():
                exp_date = gr.Textbox(label="Date (YYYY-MM-DD)", value=str(date.today()))
                exp_amount = gr.Number(label="Amount")
                exp_category = gr.Textbox(label="Category", value="General")
                exp_payment = gr.Dropdown(["cash", "card", "bank_transfer", "upi", "other"], value="cash", label="Payment Method")
            with gr.Row():
                exp_vendor = gr.Textbox(label="Vendor")
                exp_tags = gr.Textbox(label="Tags (comma-separated)")
                exp_recurring = gr.Dropdown(["none", "weekly", "monthly"], value="none", label="Recurring")
            exp_notes = gr.Textbox(label="Notes", lines=2)
            with gr.Row():
                add_exp_btn = gr.Button("Add Expense")
                gen_recurring_btn = gr.Button("Generate Due Recurring")
            expense_msg = gr.Markdown()

            gr.Markdown("### Filter & Manage")
            with gr.Row():
                flt_start = gr.Textbox(label="Start Date")
                flt_end = gr.Textbox(label="End Date")
                flt_category = gr.Textbox(label="Category")
                flt_vendor = gr.Textbox(label="Vendor")
                flt_payment = gr.Textbox(label="Payment Method")
            refresh_btn = gr.Button("Refresh Expenses")
            exp_table = gr.Dataframe(label="Expenses", interactive=False)

            with gr.Row():
                edit_id = gr.Number(label="Expense ID")
                update_btn = gr.Button("Update Expense Using Current Form")
                delete_btn = gr.Button("Delete Expense by ID")

        with gr.Tab("Categories & Budgets"):
            with gr.Row():
                cat_name = gr.Textbox(label="Category Name")
                cat_budget = gr.Number(label="Monthly Budget", value=0)
                save_cat_btn = gr.Button("Save Category/Budget")
            cat_msg = gr.Markdown()
            cats_table = gr.Dataframe(label="Categories", interactive=False)
            month_for_alert = gr.Textbox(label="Month for Alerts (YYYY-MM)", value=date.today().strftime("%Y-%m"))
            alert_btn = gr.Button("Check Budget Alerts")
            alert_msg = gr.Markdown()

        with gr.Tab("Dashboard"):
            dashboard_month = gr.Textbox(label="Month (YYYY-MM)", value=date.today().strftime("%Y-%m"))
            dash_btn = gr.Button("Load Dashboard")
            dash_text = gr.Markdown()
            cat_chart = gr.Plot(label="Top Categories")
            day_chart = gr.Plot(label="Day-wise Trend")

        with gr.Tab("Import / Export / Backup"):
            gr.Markdown("CSV mapping format: `date:Date,amount:Amount,category:Category,payment_method:Method,notes:Notes,vendor:Vendor,tags:Tags`")
            import_file = gr.File(label="Import CSV")
            mapping_text = gr.Textbox(label="Column Mapping", value="date:date,amount:amount,category:category,payment_method:payment_method,notes:notes,vendor:vendor,tags:tags,recurring_frequency:recurring_frequency")
            import_btn = gr.Button("Import CSV")
            import_msg = gr.Markdown()

            with gr.Row():
                export_start = gr.Textbox(label="Export Start Date", value=date.today().replace(day=1).isoformat())
                export_end = gr.Textbox(label="Export End Date", value=str(date.today()))
                export_btn = gr.Button("Export CSV")
            export_file = gr.File(label="Download Export")
            export_msg = gr.Markdown()

            backup_btn = gr.Button("Create SQLite Backup")
            backup_file = gr.File(label="Download Backup")
            restore_upload = gr.File(label="Restore from Backup File")
            restore_btn = gr.Button("Restore Backup")
            backup_msg = gr.Markdown()

        def on_register(username, password):
            return AuthService.register(username, password)

        def on_login(username, password):
            ok, result = AuthService.login(username, password)
            if ok:
                return result, "✅ Logged in successfully."
            return "", f"❌ {result}"

        def on_logout(token):
            AuthService.logout(token)
            return "", "Logged out."

        def on_add_expense(token, date_text, amount, category, payment_method, notes, vendor, tags, recurring):
            user_id, err = _require_auth(token)
            if err:
                return err
            try:
                return ExpenseService.add_expense(
                    user_id,
                    {
                        "date": date_text,
                        "amount": amount,
                        "category": category,
                        "payment_method": payment_method,
                        "notes": notes,
                        "vendor": vendor,
                        "tags": tags,
                        "recurring_frequency": recurring,
                    },
                )
            except Exception as exc:
                return f"Error: {exc}"

        def on_list_expenses(token, start, end, category, vendor, payment):
            user_id, err = _require_auth(token)
            if err:
                return err, _expenses_dataframe([])
            rows = ExpenseService.list_expenses(
                user_id,
                {
                    "start_date": start,
                    "end_date": end,
                    "category": category,
                    "vendor": vendor,
                    "payment_method": payment,
                },
            )
            return f"Loaded {len(rows)} expenses.", _expenses_dataframe(rows)

        def on_update_expense(token, expense_id, date_text, amount, category, payment_method, notes, vendor, tags, recurring):
            user_id, err = _require_auth(token)
            if err:
                return err
            if not expense_id:
                return "Expense ID is required."
            try:
                return ExpenseService.update_expense(
                    user_id,
                    int(expense_id),
                    {
                        "date": date_text,
                        "amount": amount,
                        "category": category,
                        "payment_method": payment_method,
                        "notes": notes,
                        "vendor": vendor,
                        "tags": tags,
                        "recurring_frequency": recurring,
                    },
                )
            except Exception as exc:
                return f"Error: {exc}"

        def on_delete_expense(token, expense_id):
            user_id, err = _require_auth(token)
            if err:
                return err
            if not expense_id:
                return "Expense ID is required."
            return ExpenseService.delete_expense(user_id, int(expense_id))

        def on_generate_recurring(token, as_of):
            user_id, err = _require_auth(token)
            if err:
                return err
            try:
                return ExpenseService.generate_due_recurring_expenses(user_id, as_of)
            except Exception as exc:
                return f"Error: {exc}"

        def on_save_category(token, name, budget):
            user_id, err = _require_auth(token)
            if err:
                return err, pd.DataFrame()
            msg = CategoryService.upsert_category(user_id, name, budget)
            cats = CategoryService.list_categories(user_id)
            return msg, pd.DataFrame(cats)

        def on_alerts(token, month):
            user_id, err = _require_auth(token)
            if err:
                return err
            alerts = CategoryService.budget_alerts(user_id, month)
            return "\n".join([f"⚠️ {a}" for a in alerts]) if alerts else "No budget alerts."

        def on_dashboard(token, month):
            user_id, err = _require_auth(token)
            if err:
                return err, None, None
            summary = DashboardService.monthly_summary(user_id, month)
            text = (
                f"Total Spent: **{summary['total']:.2f}**  \n"
                f"Total Transactions: **{summary['count']}**  \n"
                f"Top Categories: **{summary['top_categories']}**"
            )
            return text, DashboardService.build_category_chart(summary), DashboardService.build_day_trend_chart(summary)

        def on_import(token, file_obj, mapping):
            user_id, err = _require_auth(token)
            if err:
                return err
            if not file_obj:
                return "Please upload a CSV file."
            try:
                return ImportExportService.import_csv(user_id, file_obj.name, mapping)
            except Exception as exc:
                return f"Import error: {exc}"

        def on_export(token, start, end):
            user_id, err = _require_auth(token)
            if err:
                return None, err
            try:
                Path("data/exports").mkdir(parents=True, exist_ok=True)
                path = f"data/exports/expenses_{user_id}_{start}_{end}.csv"
                out = ImportExportService.export_csv(user_id, start, end, path)
                return out, f"Exported to {out}"
            except Exception as exc:
                return None, f"Export error: {exc}"

        def on_backup():
            Path("data/backups").mkdir(parents=True, exist_ok=True)
            path = f"data/backups/backup_{date.today().isoformat()}.db"
            out = ImportExportService.backup_db(path)
            return out, f"Backup created: {out}"

        def on_restore(file_obj):
            if not file_obj:
                return "Please upload backup file."
            return ImportExportService.restore_db(file_obj.name)

        reg_btn.click(on_register, [reg_username, reg_password], reg_msg)
        log_btn.click(on_login, [log_username, log_password], [session_token, log_msg])
        logout_btn.click(on_logout, [session_token], [session_token, log_msg])

        add_exp_btn.click(
            on_add_expense,
            [session_token, exp_date, exp_amount, exp_category, exp_payment, exp_notes, exp_vendor, exp_tags, exp_recurring],
            expense_msg,
        )
        refresh_btn.click(
            on_list_expenses,
            [session_token, flt_start, flt_end, flt_category, flt_vendor, flt_payment],
            [expense_msg, exp_table],
        )
        update_btn.click(
            on_update_expense,
            [session_token, edit_id, exp_date, exp_amount, exp_category, exp_payment, exp_notes, exp_vendor, exp_tags, exp_recurring],
            expense_msg,
        )
        delete_btn.click(on_delete_expense, [session_token, edit_id], expense_msg)
        gen_recurring_btn.click(on_generate_recurring, [session_token, exp_date], expense_msg)

        save_cat_btn.click(on_save_category, [session_token, cat_name, cat_budget], [cat_msg, cats_table])
        alert_btn.click(on_alerts, [session_token, month_for_alert], alert_msg)

        dash_btn.click(on_dashboard, [session_token, dashboard_month], [dash_text, cat_chart, day_chart])

        import_btn.click(on_import, [session_token, import_file, mapping_text], import_msg)
        export_btn.click(on_export, [session_token, export_start, export_end], [export_file, export_msg])
        backup_btn.click(on_backup, outputs=[backup_file, backup_msg])
        restore_btn.click(on_restore, [restore_upload], backup_msg)

    return demo
