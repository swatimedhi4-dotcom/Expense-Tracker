import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


TEST_EMAIL = "edit-test-owner@example.com"
OTHER_EMAIL = "edit-test-other@example.com"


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
            ("Edit Owner", TEST_EMAIL, generate_password_hash("secure123")),
        )
        owner_id = owner_cursor.lastrowid
        other_cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Edit Other", OTHER_EMAIL, generate_password_hash("secure123")),
        )
        other_id = other_cursor.lastrowid
        db.commit()
        return owner_id, other_id


def log_in(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Edit Owner"


def create_expense(user_id, amount=25.75, category="Food",
                   date="2026-01-15", description="Lunch"):
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, date, description),
        )
        expense_id = cursor.lastrowid
        db.commit()
        return expense_id


def test_anonymous_edit_requests_redirect_to_login(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)

    get_response = client.get(f"/expenses/{expense_id}/edit")
    post_response = client.post(
        f"/expenses/{expense_id}/edit",
        data={
            "amount": "50",
            "category": "Transport",
            "date": "2026-02-01",
            "description": "Taxi",
        },
    )

    assert get_response.status_code == 302
    assert get_response.headers["Location"].endswith("/login")
    assert post_response.status_code == 302
    assert post_response.headers["Location"].endswith("/login")


def test_owner_can_view_and_update_expense(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)
    log_in(client, owner_id)

    get_response = client.get(f"/expenses/{expense_id}/edit")
    assert get_response.status_code == 200
    assert b"Edit expense" in get_response.data
    assert b"Lunch" in get_response.data

    post_response = client.post(
        f"/expenses/{expense_id}/edit",
        data={
            "amount": "42.50",
            "category": "Transport",
            "date": "2026-02-20",
            "description": "  Bus pass  ",
        },
    )

    assert post_response.status_code == 302
    assert post_response.headers["Location"].endswith("/profile")

    with app.app_context():
        expense = get_db().execute(
            "SELECT user_id, amount, category, date, description "
            "FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
        assert expense["user_id"] == owner_id
        assert expense["amount"] == 42.50
        assert expense["category"] == "Transport"
        assert expense["date"] == "2026-02-20"
        assert expense["description"] == "Bus pass"


@pytest.mark.parametrize(
    ("amount", "category", "date", "description", "error"),
    [
        ("abc", "Food", "2026-01-15", "Lunch", b"greater than zero"),
        ("0", "Food", "2026-01-15", "Lunch", b"greater than zero"),
        ("20", "Unknown", "2026-01-15", "Lunch", b"valid category"),
        ("20", "Food", "2026-2-15", "Lunch", b"valid date"),
        ("20", "Food", "2026-02-30", "Lunch", b"valid date"),
        ("20", "Food", "2026-01-15", "x" * 256, b"255 characters"),
    ],
)
def test_invalid_edit_does_not_update_expense(
    client, users, amount, category, date, description, error
):
    owner_id, _ = users
    expense_id = create_expense(owner_id)
    log_in(client, owner_id)

    response = client.post(
        f"/expenses/{expense_id}/edit",
        data={
            "amount": amount,
            "category": category,
            "date": date,
            "description": description,
        },
    )

    assert response.status_code == 200
    assert error in response.data

    with app.app_context():
        expense = get_db().execute(
            "SELECT amount, category, date, description "
            "FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()
        assert expense["amount"] == 25.75
        assert expense["category"] == "Food"
        assert expense["date"] == "2026-01-15"
        assert expense["description"] == "Lunch"


def test_cross_user_edit_returns_404_and_does_not_mutate(client, users):
    _, other_id = users
    owner_id, _ = users
    other_expense_id = create_expense(other_id, description="Private expense")
    log_in(client, owner_id)

    get_response = client.get(f"/expenses/{other_expense_id}/edit")
    post_response = client.post(
        f"/expenses/{other_expense_id}/edit",
        data={
            "amount": "999",
            "category": "Shopping",
            "date": "2026-03-01",
            "description": "Changed",
        },
    )

    assert get_response.status_code == 404
    assert post_response.status_code == 404

    with app.app_context():
        expense = get_db().execute(
            "SELECT amount, category, date, description "
            "FROM expenses WHERE id = ?",
            (other_expense_id,),
        ).fetchone()
        assert expense["amount"] == 25.75
        assert expense["category"] == "Food"
        assert expense["date"] == "2026-01-15"
        assert expense["description"] == "Private expense"


def test_missing_expense_returns_404(client, users):
    owner_id, _ = users
    log_in(client, owner_id)

    assert client.get("/expenses/999999/edit").status_code == 404
    assert client.post(
        "/expenses/999999/edit",
        data={
            "amount": "10",
            "category": "Food",
            "date": "2026-01-15",
            "description": "Missing",
        },
    ).status_code == 404


def test_profile_contains_edit_link_for_owned_expense(client, users):
    owner_id, _ = users
    expense_id = create_expense(owner_id)
    log_in(client, owner_id)

    response = client.get("/profile")

    assert response.status_code == 200
    assert f"/expenses/{expense_id}/edit".encode() in response.data
