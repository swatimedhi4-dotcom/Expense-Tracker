from datetime import date

import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


TEST_EMAIL = "profile-test-user@example.com"
OTHER_EMAIL = "profile-other-user@example.com"


@pytest.fixture(autouse=True)
def clean_test_users():
    with app.app_context():
        db = get_db()
        db.execute(
            "DELETE FROM users WHERE email IN (?, ?)",
            (TEST_EMAIL, OTHER_EMAIL),
        )
        db.commit()

    yield

    with app.app_context():
        db = get_db()
        db.execute(
            "DELETE FROM users WHERE email IN (?, ?)",
            (TEST_EMAIL, OTHER_EMAIL),
        )
        db.commit()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def users():
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Profile Test", TEST_EMAIL, generate_password_hash("secure123")),
        )
        user_id = cursor.lastrowid
        other_cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Other User", OTHER_EMAIL, generate_password_hash("secure123")),
        )
        other_id = other_cursor.lastrowid
        db.commit()
        return user_id, other_id


def test_profile_requires_login(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_displays_authenticated_user_totals_and_expenses(client, users):
    user_id, other_id = users
    current_month = date.today().strftime("%Y-%m")

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 125.50, "Food", f"{current_month}-20", "Groceries"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 75.25, "Transport", "2020-01-10", "Bus pass"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (other_id, 999.99, "Shopping", f"{current_month}-21", "Other expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Profile Test" in response.data
    assert b"profile-test-user@example.com" in response.data
    assert b"\xe2\x82\xb9125.50" in response.data
    assert b"\xe2\x82\xb9200.75" in response.data
    assert b"Groceries" in response.data
    assert b"Other User" not in response.data
    assert b"Other expense" not in response.data


def test_profile_empty_state(client, users):
    user_id, _ = users

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"No expenses yet" in response.data
    assert b"\xe2\x82\xb90.00" in response.data
