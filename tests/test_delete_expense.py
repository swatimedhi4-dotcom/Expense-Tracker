import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


TEST_EMAIL = "delete-test-owner@example.com"
OTHER_EMAIL = "delete-test-other@example.com"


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
        owner_cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Delete Owner", TEST_EMAIL, generate_password_hash("secure123")),
        )
        owner_id = owner_cursor.lastrowid
        other_cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Delete Other", OTHER_EMAIL, generate_password_hash("secure123")),
        )
        other_id = other_cursor.lastrowid
        db.commit()
        return owner_id, other_id


def log_in(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Delete Owner"


def create_expense(user_id, amount=25.75, description="Lunch"):
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, "Food", "2026-01-15", description),
        )
        expense_id = cursor.lastrowid
        db.commit()
        return expense_id


def test_anonymous_delete_redirects_and_does_not_delete(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)

    response = client.post(
        f"/expenses/{expense_id}/delete",
        data={"user_id": "999"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with app.app_context():
        expense = get_db().execute(
            "SELECT id FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
        assert expense is not None


def test_owner_can_delete_expense(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)
    log_in(client, owner_id)

    response = client.post(f"/expenses/{expense_id}/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")
    with app.app_context():
        expense = get_db().execute(
            "SELECT id FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
        assert expense is None


def test_delete_only_removes_owned_matching_expense(client, users):
    owner_id, other_id = users
    owner_expense = create_expense(owner_id, description="Owner")
    owner_other_expense = create_expense(owner_id, description="Keep")
    other_expense = create_expense(other_id, description="Other")
    log_in(client, owner_id)

    response = client.post(f"/expenses/{owner_expense}/delete")

    assert response.status_code == 302
    with app.app_context():
        db = get_db()
        assert db.execute(
            "SELECT id FROM expenses WHERE id = ?", (owner_expense,)
        ).fetchone() is None
        assert db.execute(
            "SELECT id FROM expenses WHERE id = ?", (owner_other_expense,)
        ).fetchone() is not None
        assert db.execute(
            "SELECT id FROM expenses WHERE id = ?", (other_expense,)
        ).fetchone() is not None


def test_cross_user_and_missing_expenses_return_404(client, users):
    owner_id, other_id = users
    other_expense = create_expense(other_id, description="Private")
    log_in(client, owner_id)

    cross_user = client.post(f"/expenses/{other_expense}/delete")
    missing = client.post("/expenses/999999/delete")

    assert cross_user.status_code == 404
    assert missing.status_code == 404
    with app.app_context():
        expense = get_db().execute(
            "SELECT description FROM expenses WHERE id = ?",
            (other_expense,),
        ).fetchone()
        assert expense["description"] == "Private"


def test_get_delete_does_not_delete_and_profile_contains_controls(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)
    log_in(client, owner_id)

    get_response = client.get(f"/expenses/{expense_id}/delete")
    profile_response = client.get("/profile")

    assert get_response.status_code == 405
    assert profile_response.status_code == 200
    assert f"/expenses/{expense_id}/delete".encode() in profile_response.data
    assert b"expense-delete-form" in profile_response.data
    assert b"Delete this expense" not in profile_response.data


def test_stale_session_redirects_to_login(client, users):
    with client.session_transaction() as session:
        session["user_id"] = 999999

    response = client.post("/expenses/1/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
