import pytest
import sqlite3

from app import app, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):

    database = tmp_path / "test_finance.db"

    monkeypatch.setitem(
        app.config,
        "DATABASE",
        str(database)
    )

    app.config["TESTING"] = True

    init_db()

    with app.test_client() as client:
        yield client


# Тест 1. Проверка главной страницы
def test_home_page(client):

    response = client.get("/")

    assert response.status_code == 200
    assert b"Finance Tracker" in response.data


# Тест 2. Добавление дохода и расхода
def test_add_income_and_expense(client):

    client.post(
        "/transactions",
        data={
            "title": "Salary",
            "type": "income",
            "amount": "1000"
        }
    )

    response = client.post(
        "/transactions",
        data={
            "title": "Food",
            "type": "expense",
            "amount": "250"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"1000.00" in response.data
    assert b"250.00" in response.data
    assert b"750.00" in response.data


# Тест 3. Проверка отрицательного и нулевого значения
@pytest.mark.parametrize("amount", ["0", "-100"])
def test_invalid_amount(client, amount):

    response = client.post(
        "/transactions",
        data={
            "title": "Invalid operation",
            "type": "expense",
            "amount": amount
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    assert (
        "Сумма должна быть больше нуля.".encode("utf-8")
        in response.data
    )

    assert b"0.00" in response.data


# Тест 4. Проверка некорректного типа операции
def test_invalid_transaction_type(client):

    response = client.post(
        "/transactions",
        data={
            "title": "Test",
            "type": "transfer",
            "amount": "100"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert (
        "Некорректный тип операции.".encode("utf-8")
        in response.data
    )


# Тест 5. Проверка пустого названия
def test_empty_title(client):

    response = client.post(
        "/transactions",
        data={
            "title": "   ",
            "type": "income",
            "amount": "100"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert (
        "Укажите название операции".encode("utf-8")
        in response.data
    )
