import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_homepage_replaces_breakdown_with_profile_access_card(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Your Spendly Space" in response.data
    assert b"Your finances, one place." in response.data
    assert b"Go to My Profile" in response.data
    assert b'href="/profile"' in response.data
    assert b"March 2026" not in response.data
    assert b"\xe2\x82\xb912,450" not in response.data


def test_profile_card_points_logged_out_visitor_to_profile_guard(client):
    response = client.get("/")
    profile_response = client.get("/profile")

    assert b'href="/profile"' in response.data
    assert profile_response.status_code == 302
    assert profile_response.headers["Location"].endswith("/login")


def test_profile_card_does_not_bypass_stale_session_guard(client):
    with client.session_transaction() as session:
        session["user_id"] = 999999
        session["user_name"] = "Refresh Test"

    response = client.get("/")
    stale_profile_response = client.get("/profile")

    assert b'href="/profile"' in response.data
    assert stale_profile_response.status_code == 302
    assert stale_profile_response.headers["Location"].endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session
