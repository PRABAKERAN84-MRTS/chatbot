FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 7860

ENV EXPENSE_DB_PATH=data/expense_manager.db

CMD ["python", "app.py"]
