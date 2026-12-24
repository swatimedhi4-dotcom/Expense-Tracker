import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


TEST_EMAIL = "add-test-owner@example.com"
OTHER_EMAIL = "add-test-other@example.com"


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
            ("Add Owner", TEST_EMAIL, generate_password_hash("secure123")),
        )
        owner_id = owner_cursor.lastrowid
        other_cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Add Other", OTHER_EMAIL, generate_password_hash("secure123")),
        )
        other_id = other_cursor.lastrowid
        db.commit()
        return owner_id, other_id


def log_in(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Add Owner"


def test_anonymous_add_requests_redirect_to_login(client, users):
    get_response = client.get("/expenses/add")
    post_response = client.post(
        "/expenses/add",
        data={
            "amount": "20",
            "category": "Food",
            "date": "2026-01-15",
            "description": "Lunch",
        },
    )

    assert get_response.status_code == 302
    assert get_response.headers["Location"].endswith("/login")
    assert post_response.status_code == 302
    assert post_response.headers["Location"].endswith("/login")


def test_owner_can_view_add_form(client, users):
    owner_id, _ = users
    log_in(client, owner_id)

    response = client.get("/expenses/add")

    assert response.status_code == 200
    assert b"Add expense" in response.data
    for category in (
        "Food",
        "Transport",
        "Bills",
        "Health",
        "Entertainment",
        "Shopping",
        "Other",
    ):
        assert category.encode() in response.data


def test_valid_add_creates_owned_expense(client, users):
    owner_id, other_id = users
    log_in(client, owner_id)

    response = client.post(
        "/expenses/add",
        data={
            "amount": "42.50",
            "category": "Transport",
            "date": "2026-02-20",
            "description": "  Bus pass  ",
            "user_id": str(other_id),
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")

    with app.app_context():
        expense = get_db().execute(
            "SELECT user_id, amount, category, date, description "
            "FROM expenses "
            "ORDER BY id DESC LIMIT 1",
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
        ("-20", "Food", "2026-01-15", "Lunch", b"greater than zero"),
        ("20", "Unknown", "2026-01-15", "Lunch", b"valid category"),
        ("20", "Food", "2026-2-15", "Lunch", b"valid date"),
        ("20", "Food", "2026-02-30", "Lunch", b"valid date"),
        ("20", "Food", "2026-01-15", "x" * 256, b"255 characters"),
    ],
)
def test_invalid_add_does_not_insert_expense(
    client,
    users,
    amount,
    category,
    date,
    description,
    error,
):
    owner_id, _ = users
    log_in(client, owner_id)

    with app.app_context():
        count_before = get_db().execute(
            "SELECT COUNT(*) FROM expenses WHERE user_id = ?",
            (owner_id,),
        ).fetchone()[0]

    response = client.post(
        "/expenses/add",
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
        count_after = get_db().execute(
            "SELECT COUNT(*) FROM expenses WHERE user_id = ?",
            (owner_id,),
        ).fetchone()[0]
        assert count_after == count_before


def test_profile_contains_add_expense_action(client, users):
    owner_id, _ = users
    log_in(client, owner_id)

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"/expenses/add" in response.data
