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


def test_profile_filtered_request_requires_login(client):
    response = client.get(
        "/profile",
        query_string={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_clears_stale_session(client):
    with client.session_transaction() as session:
        session["user_id"] = 999999
        session["user_name"] = "Deleted User"

    response = client.get(
        "/profile",
        query_string={"from_date": "2026-01-01"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "user_name" not in session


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


def test_profile_unfiltered_is_newest_first_and_limited_to_five(client, users):
    user_id, _ = users

    with app.app_context():
        db = get_db()
        db.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (user_id, 10.00, "Food", "2026-01-01", "Oldest excluded"),
                (user_id, 20.00, "Food", "2026-01-02", "Second oldest"),
                (user_id, 30.00, "Food", "2026-01-03", "Third newest"),
                (user_id, 40.00, "Food", "2026-01-04", "Fourth newest"),
                (user_id, 50.00, "Food", "2026-01-05", "Second newest"),
                (user_id, 60.00, "Food", "2026-01-06", "Newest expense"),
            ],
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Newest expense" in response.data
    assert b"Second newest" in response.data
    assert b"Oldest excluded" not in response.data
    assert response.data.index(b"Newest expense") < response.data.index(b"Second newest")
    assert response.data.index(b"Second newest") < response.data.index(b"Second oldest")


def test_profile_date_filter_uses_inclusive_range(client, users):
    user_id, other_id = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-10", "Boundary start"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 20.00, "Transport", "2026-01-20", "Inside range"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 30.00, "Bills", "2026-01-31", "Boundary end"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 35.00, "Bills", "2026-02-01", "Outside range"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (other_id, 40.00, "Shopping", "2026-01-20", "Other expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get(
        "/profile",
        query_string={"from_date": "2026-01-10", "to_date": "2026-01-31"},
    )

    assert response.status_code == 200
    assert b"Boundary start" in response.data
    assert b"Inside range" in response.data
    assert b"Boundary end" in response.data
    assert b"Outside range" not in response.data
    assert b"Other expense" not in response.data


def test_profile_date_filter_supports_single_bounds(client, users):
    user_id, _ = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-05", "Before range"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 20.00, "Transport", "2026-02-05", "After range"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    from_response = client.get(
        "/profile",
        query_string={"from_date": "2026-02-01"},
    )
    assert b"After range" in from_response.data
    assert b"Before range" not in from_response.data

    to_response = client.get(
        "/profile",
        query_string={"to_date": "2026-01-31"},
    )
    assert b"Before range" in to_response.data
    assert b"After range" not in to_response.data


@pytest.mark.parametrize(
    "query_string",
    [
        {"from_date": "2026-2-01", "to_date": "2026-02-28"},
        {"from_date": "2026-02-30", "to_date": "2026-03-01"},
        {"from_date": "abc", "to_date": "2026-03-01"},
        {"from_date": "2026-03-01", "to_date": "2026-02-01"},
    ],
)
def test_profile_invalid_date_filter_shows_error_and_unfiltered_results(
    client, users, query_string
):
    user_id, _ = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-15", "Unfiltered expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get("/profile", query_string=query_string)

    assert response.status_code == 200
    assert b"role=\"alert\"" in response.data
    assert b"Unfiltered expense" in response.data


@pytest.mark.parametrize(
    ("query_string", "preserved_from", "preserved_to"),
    [
        (
            {"from_date": "2026-2-01", "to_date": "2026-02-28"},
            b'value="2026-2-01"',
            b'value="2026-02-28"',
        ),
        (
            {"from_date": "2026-03-01", "to_date": "2026-02-30"},
            b'value="2026-03-01"',
            b'value="2026-02-30"',
        ),
        (
            {"from_date": "2026-03-01", "to_date": "2026-02-01"},
            b'value="2026-03-01"',
            b'value="2026-02-01"',
        ),
    ],
)
def test_profile_invalid_filter_preserves_submitted_values(
    client, users, query_string, preserved_from, preserved_to
):
    user_id, other_id = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-15", "Owned expense"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (other_id, 999.00, "Shopping", "2026-01-15", "Leaked expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get("/profile", query_string=query_string)

    assert response.status_code == 200
    assert b"role=\"alert\"" in response.data
    assert preserved_from in response.data
    assert preserved_to in response.data
    assert b"Owned expense" in response.data
    assert b"Leaked expense" not in response.data
    assert b"\xe2\x82\xb910.00" in response.data
    assert b"\xe2\x82\xb91009.00" not in response.data


def test_profile_filter_reset_link_and_valid_empty_state(client, users):
    user_id, _ = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-15", "January expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get(
        "/profile",
        query_string={"from_date": "2026-03-01", "to_date": "2026-03-31"},
    )

    assert response.status_code == 200
    assert b'href="/profile"' in response.data
    assert b"Reset" in response.data
    assert b"No expenses yet" in response.data
    assert b"Start tracking your spending to see it here" in response.data
    assert b"January expense" not in response.data


def test_profile_blank_bounds_are_unfiltered(client, users):
    user_id, _ = users

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 10.00, "Food", "2026-01-15", "Any expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get(
        "/profile",
        query_string={"from_date": "   ", "to_date": "   "},
    )

    assert response.status_code == 200
    assert b"Any expense" in response.data
    assert b"role=\"alert\"" not in response.data


def test_profile_valid_filter_does_not_change_summary_cards(client, users):
    user_id, _ = users
    current_month = date.today().strftime("%Y-%m")

    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 125.50, "Food", f"{current_month}-10", "January expense"),
        )
        db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, 75.25, "Transport", "2020-01-10", "Old expense"),
        )
        db.commit()

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["user_name"] = "Profile Test"

    response = client.get(
        "/profile",
        query_string={"from_date": "2020-01-10", "to_date": "2020-01-10"},
    )

    assert response.status_code == 200
    assert b"\xe2\x82\xb9125.50" in response.data
    assert b"\xe2\x82\xb9200.75" in response.data
    assert b"<strong>2</strong>" in response.data
    assert b"Old expense" in response.data
    assert b"January expense" not in response.data
