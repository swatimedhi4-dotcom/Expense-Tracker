import pytest
from werkzeug.security import check_password_hash

from app import app
from database.db import get_db


@pytest.fixture(autouse=True)
def clean_test_users():
    with app.app_context():
        db = get_db()
        db.execute(
            "DELETE FROM users WHERE email LIKE 'registration-test-%@example.com'"
        )
        db.commit()

    yield

    with app.app_context():
        db = get_db()
        db.execute(
            "DELETE FROM users WHERE email LIKE 'registration-test-%@example.com'"
        )
        db.commit()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_get_register(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b"Create your account" in response.data


def test_valid_registration_redirects_and_stores_hashed_password(client):
    response = client.post(
        "/register",
        data={
            "name": "  Test User  ",
            "email": "  Registration-Test-User@example.com  ",
            "password": "secure123",
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with app.app_context():
        user = get_db().execute(
            "SELECT name, email, password_hash FROM users "
            "WHERE email = ?",
            ("registration-test-user@example.com",),
        ).fetchone()

        assert user is not None
        assert user["name"] == "Test User"
        assert check_password_hash(user["password_hash"], "secure123")
        assert "secure123" not in user["password_hash"]


def test_duplicate_email_is_rejected(client):
    client.post(
        "/register",
        data={
            "name": "First User",
            "email": "registration-test-duplicate@example.com",
            "password": "secure123",
        },
    )

    response = client.post(
        "/register",
        data={
            "name": "Second User",
            "email": "REGISTRATION-TEST-DUPLICATE@EXAMPLE.COM",
            "password": "another123",
        },
    )

    assert response.status_code == 200
    assert b"An account with this email already exists" in response.data

    with app.app_context():
        count = get_db().execute(
            "SELECT COUNT(*) FROM users WHERE email = ?",
            ("registration-test-duplicate@example.com",),
        ).fetchone()[0]
        assert count == 1


@pytest.mark.parametrize(
    ("field_values", "error"),
    [
        (
            {"name": " ", "email": "registration-test-name@example.com",
             "password": "secure123"},
            b"Please enter your full name",
        ),
        (
            {"name": "Test User", "email": "not-an-email",
             "password": "secure123"},
            b"Please enter a valid email address",
        ),
        (
            {"name": "Test User",
             "email": "registration-test-password@example.com",
             "password": "short"},
            b"Password must be at least 8 characters",
        ),
    ],
)
def test_invalid_registration_is_rejected(client, field_values, error):
    response = client.post("/register", data=field_values)

    assert response.status_code == 200
    assert error in response.data
    assert b'name="name"' in response.data
    assert b'name="email"' in response.data
