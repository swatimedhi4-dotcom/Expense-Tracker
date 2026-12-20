import pytest
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


TEST_EMAIL = "login-test-user@example.com"


@pytest.fixture(autouse=True)
def clean_test_user():
    with app.app_context():
        db = get_db()
        db.execute("DELETE FROM users WHERE email = ?", (TEST_EMAIL,))
        db.commit()

    yield

    with app.app_context():
        db = get_db()
        db.execute("DELETE FROM users WHERE email = ?", (TEST_EMAIL,))
        db.commit()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def test_user():
    with app.app_context():
        db = get_db()
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Login Test User", TEST_EMAIL, generate_password_hash("secure123")),
        )
        db.commit()
        return cursor.lastrowid


def test_get_login(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"Welcome back" in response.data
    assert b'name="email"' in response.data
    assert b'name="password"' in response.data


def test_valid_login_redirects_and_creates_session(client, test_user):
    response = client.post(
        "/login",
        data={"email": TEST_EMAIL, "password": "secure123"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")

    with client.session_transaction() as session:
        assert session["user_id"] == test_user
        assert session["user_name"] == "Login Test User"


def test_login_email_is_case_insensitive(client, test_user):
    response = client.post(
        "/login",
        data={"email": "  LOGIN-TEST-USER@EXAMPLE.COM  ", "password": "secure123"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


@pytest.mark.parametrize(
    "credentials",
    [
        {"email": "unknown@example.com", "password": "secure123"},
        {"email": TEST_EMAIL, "password": "incorrect123"},
    ],
)
def test_invalid_login_shows_generic_error_without_session(client, test_user, credentials):
    response = client.post("/login", data=credentials)

    assert response.status_code == 200
    assert b"Invalid email or password." in response.data

    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "user_name" not in session


def test_failed_login_preserves_email_but_not_password(client):
    response = client.post(
        "/login",
        data={"email": "  LOGIN-TEST-USER@EXAMPLE.COM  ", "password": "secret"},
    )

    assert response.status_code == 200
    assert b"value=\"login-test-user@example.com\"" in response.data
    assert b"secret" not in response.data


def test_logout_clears_session_and_redirects(client):
    with client.session_transaction() as session:
        session["user_id"] = 123
        session["user_name"] = "Test User"

    response = client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "user_name" not in session


def test_profile_placeholder_shows_logout_link(client):
    with client.session_transaction() as session:
        session["user_id"] = 123
        session["user_name"] = "Test User"

    response = client.get("/profile")

    assert response.status_code == 200
    assert b'href="/logout">Logout</a>' in response.data
