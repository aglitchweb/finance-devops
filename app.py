
import logging
import os
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path
from contextlib import closing

from flask import Flask, flash, redirect, render_template, request, url_for


# Основные настройки приложения
BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "local-development-key"
)

app.config["DATABASE"] = os.environ.get(
    "DATABASE_PATH",
    str(BASE_DIR / "instance" / "finance.db")
)

# Настройка журналирования
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)


# Подключение к базе данных
def get_db():
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    return connection


# Создание таблицы операций
def init_db():
    database_path = Path(app.config["DATABASE"])
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.commit()


# Главная страница
@app.route("/")
def index():
    with closing(get_db()) as connection:
        transactions = connection.execute("""
            SELECT * FROM transactions
            ORDER BY id DESC
        """).fetchall()

        totals = connection.execute("""
            SELECT
                COALESCE(SUM(
                    CASE WHEN type = 'income'
                    THEN amount_cents ELSE 0 END
                ), 0) AS income,

                COALESCE(SUM(
                    CASE WHEN type = 'expense'
                    THEN amount_cents ELSE 0 END
                ), 0) AS expenses

            FROM transactions
        """).fetchone()

    income = totals["income"] / 100
    expenses = totals["expenses"] / 100
    balance = income - expenses

    return render_template(
        "index.html",
        transactions=transactions,
        income=income,
        expenses=expenses,
        balance=balance
    )

# Проверка доступности приложения
@app.route("/health")
def health():
    return {"status": "ok"}, 200

# Добавление финансовой операции
@app.route("/transactions", methods=["POST"])
def add_transaction():
    title = request.form.get("title", "").strip()
    transaction_type = request.form.get("type", "")
    amount_value = request.form.get("amount", "")

    # Проверка названия
    if not title or len(title) > 100:
        flash("Укажите название операции (до 100 символов).", "error")
        return redirect(url_for("index"))

    # Проверка типа операции
    if transaction_type not in ("income", "expense"):
        flash("Некорректный тип операции.", "error")
        return redirect(url_for("index"))

    # Проверка суммы
    try:
        amount = Decimal(amount_value)

        if not amount.is_finite():
            raise InvalidOperation

        if amount <= 0:
            flash("Сумма должна быть больше нуля.", "error")
            return redirect(url_for("index"))

        if amount > Decimal("1000000000000.00"):
            flash("Слишком большая сумма.", "error")
            return redirect(url_for("index"))

        if amount != amount.quantize(Decimal("0.01")):
            flash("Допускается не более двух знаков после запятой.", "error")
            return redirect(url_for("index"))

        amount_cents = int(amount * 100)

    except (InvalidOperation, ValueError):
        flash("Введите корректную сумму.", "error")
        return redirect(url_for("index"))

    # Сохранение операции
    with closing(get_db()) as connection:
        connection.execute("""
            INSERT INTO transactions (title, type, amount_cents)
            VALUES (?, ?, ?)
        """, (title, transaction_type, amount_cents))

        connection.commit()

    app.logger.info(
        "Transaction added: type=%s, amount_cents=%s",
        transaction_type,
        amount_cents
    )

    flash("Финансовая операция успешно добавлена.", "success")

    return redirect(url_for("index"))


# Инициализация базы данных
init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
