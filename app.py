import re
import sqlite3
from datetime import date

from flask import Flask, redirect, render_template, request, session, url_for
from database.db import close_db, get_db, init_db, seed_db
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "spendly-development-secret"
app.teardown_appcontext(close_db)


with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", name="", email="", error=None)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Please enter your full name.",
        )

    if not email or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Please enter a valid email address.",
        )

    if len(password) < 8:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="Password must be at least 8 characters.",
        )

    db = get_db()
    existing_user = db.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()

    if existing_user is not None:
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="An account with this email already exists.",
        )

    try:
        db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return render_template(
            "register.html",
            name=name,
            email=email,
            error="An account with this email already exists.",
        )

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", email="", error=None)

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = get_db().execute(
        "SELECT id, name, email, password_hash "
        "FROM users WHERE lower(email) = ?",
        (email,),
    ).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html",
            email=email,
            error="Invalid email or password.",
        )

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    db = get_db()
    user = db.execute(
        "SELECT id, name, email, created_at "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.clear()
        return redirect(url_for("login"))

    current_month = date.today().strftime("%Y-%m")
    monthly_total = db.execute(
        "SELECT COALESCE(SUM(amount), 0) "
        "FROM expenses "
        "WHERE user_id = ? AND substr(date, 1, 7) = ?",
        (user_id, current_month),
    ).fetchone()[0]

    totals = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
        "FROM expenses WHERE user_id = ?",
        (user_id,),
    ).fetchone()

    recent_expenses = db.execute(
        "SELECT date, category, description, amount "
        "FROM expenses "
        "WHERE user_id = ? "
        "ORDER BY date DESC, id DESC "
        "LIMIT 5",
        (user_id,),
    ).fetchall()

    return render_template(
        "profile.html",
        user=user,
        monthly_total=monthly_total,
        total_spent=totals["total"],
        expense_count=totals["count"],
        recent_expenses=recent_expenses,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
