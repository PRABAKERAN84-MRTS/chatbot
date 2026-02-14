# Expense Manager (Gradio + SQLite)

A production-ready, open-source **Expense Manager** web app built with Python and Gradio.

## Features
- Local authentication (register/login/logout) with bcrypt hashing via passlib.
- Expense CRUD (date, amount, category, payment method, notes, vendor, tags).
- Recurring expenses (weekly/monthly) with next-due generation.
- Category management + monthly budgets + budget overrun alerts.
- Dashboard with monthly summary, top categories pie chart, and day-wise trend chart.
- Date/category/vendor/payment filters.
- CSV import/export with configurable column mapping.
- SQLite backup/restore.
- Offline-friendly after dependencies are installed.

## Project Structure

```text
expense-manager/
├── app.py
├── db/
│   └── database.py
├── models/
│   └── entities.py
├── services/
│   ├── auth_service.py
│   ├── category_service.py
│   ├── dashboard_service.py
│   ├── expense_service.py
│   └── import_export_service.py
├── ui/
│   └── gradio_app.py
├── utils/
│   ├── security.py
│   └── validation.py
├── data/                     # created at runtime, contains SQLite DB/backups/exports
├── requirements.txt
├── Dockerfile
└── README.md
```

## Local Run

1. Create a virtual environment (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   python app.py
   ```

4. Open browser:
   - `http://127.0.0.1:7860`

## Environment Variables
- `EXPENSE_DB_PATH` (optional): custom SQLite path, default is `data/expense_manager.db`.

## CSV Import Mapping
Use mapping format:

```text
date:Date,amount:Amount,category:Category,payment_method:Method,notes:Notes,vendor:Vendor,tags:Tags,recurring_frequency:Recurring
```

Required target keys: `date`, `amount`, `category`, `payment_method`.

## Docker

Build:
```bash
docker build -t expense-manager .
```

Run:
```bash
docker run -p 7860:7860 -v $(pwd)/data:/app/data expense-manager
```

## Deploy Notes

### Hugging Face Spaces (Gradio)
- SDK: **Gradio**
- App file: `app.py`
- Ensure `requirements.txt` is present.
- Persistent storage is ephemeral on free tier; use backup/export regularly.

### Render / Railway
- Start command: `python app.py`
- Set persistent disk for `data/` if available.

## Security Notes
- Passwords are hashed using bcrypt.
- SQL uses parameterized queries only.
- Basic session token stored in SQLite with expiry.
- For multi-user internet deployment, place behind HTTPS reverse proxy and consider CSRF/session hardening.
